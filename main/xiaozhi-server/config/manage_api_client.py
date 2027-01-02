import os
import base64
import asyncio
import functools
import threading
import traceback
from typing import Optional, Dict

import httpx

from config.placeholder import is_placeholder

TAG = __name__

# Slice size of _retry_wait: finishes within ~100 ms after safe_close, with negligible
# polling cost
_RETRY_WAIT_SLICE = 0.1


class DeviceNotFoundException(Exception):
    pass


class DeviceBindException(Exception):
    def __init__(self, bind_code):
        self.bind_code = bind_code
        super().__init__(f"Device binding error, binding code: {bind_code}")


class ManageApiShutdownError(Exception):
    """Raised when safe_close interrupts a retry wait. __cause__ keeps the last failure."""


class ManageApiClient:
    _instance = None
    _instance_lock = threading.Lock()  # Protects reads and writes of _instance and _closed
    _secret = None
    _closed = False  # Set to True after safe_close(). No new connections are created once closed

    def __new__(cls, config):
        """Singleton that ensures one global instance and accepts configuration
        parameters"""
        with cls._instance_lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._init_client(config)
            return cls._instance

    @classmethod
    def _init_client(cls, config):
        """Initialize the configuration (the client is created later)"""
        cls.config = config.get("manager-api")

        if not cls.config:
            raise Exception("manager-api configuration error")

        if not cls.config.get("url") or not cls.config.get("secret"):
            raise Exception("The url or secret of manager-api is configured incorrectly")

        if is_placeholder(cls.config.get("secret")):
            raise Exception("Configure the manager-api secret first")

        cls._secret = cls.config.get("secret")
        cls.max_retries = cls.config.get("max_retries", 6)  # Maximum number of retries
        cls.retry_delay = cls.config.get("retry_delay", 10)  # Initial retry delay (seconds)
        # Do not create the AsyncClient here. It is created when actually used
        cls._closed = False

    @classmethod
    def _build_client(cls) -> httpx.AsyncClient:
        """Create an AsyncClient dedicated to one business request (including retries).

        Constraints: the caller closes it with ``async with`` in the same loop, and it
        must not be cached across requests. It is created outside the lock so concurrent
        requests do not block the event loop.
        """
        with cls._instance_lock:
            if cls._closed:
                raise Exception("ManageApiClient is closed and no longer creates HTTP clients")
            base_url = cls.config.get("url")
            secret = cls._secret
            timeout = cls.config.get("timeout", 30)
        return httpx.AsyncClient(
            base_url=base_url,
            headers={
                "User-Agent": f"PythonClient/2.0 (PID:{os.getpid()})",
                "Accept": "application/json",
                "Authorization": "Bearer " + secret,
            },
            timeout=timeout,
            # Connections are reused only within this request. keepalive_expiry always
            # exceeds retry_delay, so pooled connections do not expire while waiting to
            # retry.
            limits=httpx.Limits(
                max_keepalive_connections=1,
                keepalive_expiry=max(30, cls.retry_delay + 5),
            ),
            trust_env=False,
            # verify=True creates a new context: httpcore modifies the given context in
            # place when connecting (without a lock), so concurrent handshakes on a
            # shared singleton would race.
            verify=True,
        )

    @classmethod
    async def _async_request(
        cls, client: httpx.AsyncClient, method: str, endpoint: str, **kwargs
    ) -> Dict:
        """Run one request on the given client. The connection returns to the pool as
        soon as the response is read."""
        endpoint = endpoint.lstrip("/")
        response = None
        try:
            response = await client.request(method, endpoint, **kwargs)
            response.raise_for_status()
            result = response.json()
            if result.get("code") == 10041:
                raise DeviceNotFoundException(result.get("msg"))
            elif result.get("code") == 10042:
                raise DeviceBindException(result.get("msg"))
            elif result.get("code") != 0:
                raise Exception(f"API returned an error: {result.get('msg', 'unknown error')}")
            return result.get("data")
        finally:
            if response is not None:
                try:
                    await response.aclose()
                except Exception:
                    # Constraint: exceptions during release must be swallowed, so they
                    # do not hide the business exception or break the retry decision
                    pass

    @classmethod
    def _should_retry(cls, exception: Exception) -> bool:
        """Decide whether an exception should be retried"""
        # Network connection errors
        if isinstance(
            exception, (httpx.ConnectError, httpx.TimeoutException, httpx.NetworkError)
        ):
            return True

        # RPE is retried only for the "without sending a response" variant (no response
        # started, so it is safe). With the truncated variant, the request may already
        # be processed and would be submitted twice. If the message text changes, this
        # falls back to no retry.
        if isinstance(exception, httpx.RemoteProtocolError):
            return "without sending a response" in str(exception)

        # HTTP status code errors
        if isinstance(exception, httpx.HTTPStatusError):
            status_code = exception.response.status_code
            return status_code in [408, 429, 500, 502, 503, 504]

        return False

    @classmethod
    async def _retry_wait(cls):
        """Retry wait that safe_close() can interrupt (polls _closed in 100 ms slices).

        Constraint: do not sleep for the full retry_delay at once, or shutdown would
        take a whole retry cycle.
        """
        remaining = cls.retry_delay
        while remaining > 0 and not cls._closed:
            step = min(_RETRY_WAIT_SLICE, remaining)
            await asyncio.sleep(step)
            remaining -= step

    @classmethod
    async def _execute_async_request(cls, method: str, endpoint: str, **kwargs) -> Dict:
        """Runs business requests with retries.

        Constraint: the client is created once for the whole retry process and closed by
        ``async with`` at the end. safe_close does not cancel an attempt that has
        started. It only interrupts the retry wait (raises ManageApiShutdownError).
        """
        client = cls._build_client()
        async with client:
            retry_count = 0

            while retry_count <= cls.max_retries:
                try:
                    # Run the async request
                    return await cls._async_request(client, method, endpoint, **kwargs)
                except Exception as e:
                    # Decide whether to retry
                    if retry_count < cls.max_retries and cls._should_retry(e):
                        retry_count += 1
                        print(
                            f"{method} {endpoint} async request failed. Retry {retry_count} in {cls.retry_delay:.1f} seconds"
                        )
                        await cls._retry_wait()
                        if cls._closed:
                            # The shutdown case must be distinguishable: a bare raise
                            # would make an early exit look like network jitter and hide
                            # the signal that the service is going offline
                            raise ManageApiShutdownError(
                                f"safe_close interrupted the retry wait: {e}") from e
                        continue
                    else:
                        # No retry, raise the exception directly
                        raise

    @classmethod
    def _get_instance(cls) -> Optional["ManageApiClient"]:
        """Get a reference to the singleton instance in a thread-safe way.

        Constraint: callers must keep the returned local reference. Do not read
        _instance again after a None check (TOCTOU window).
        """
        with cls._instance_lock:
            return cls._instance

    @classmethod
    def safe_close(cls):
        """Close the request entry point. Requests in progress release their clients in
        their own event loops.

        Requests that have started are not canceled. Retry waits are interrupted and
        remaining retries are skipped (see _retry_wait).
        """
        with cls._instance_lock:
            cls._closed = True
            cls._instance = None


def api_guard(error_msg: str = None, raise_when_closed: bool = False):
    """Decorator: gets the singleton instance, checks for None, and handles exceptions
    in one place

    - Gets a local reference to the instance once through _get_instance() and passes it
    as the first argument of the decorated function, which removes the TOCTOU race with
    safe_close();
      - If the instance is not initialized or is closed: raise_when_closed=True raises a
      clear exception (for functions on the startup path), otherwise returns None
      silently (for daemon threads);
    - If error_msg is not None, catches request exceptions, logs them, and returns None;
      if None, the exception is raised as is and handled by the caller.
    """

    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            instance = ManageApiClient._get_instance()
            if instance is None:
                if raise_when_closed:
                    raise Exception("ManageApiClient is not initialized or is closed")
                return None
            if error_msg is None:
                return await func(instance, *args, **kwargs)
            try:
                return await func(instance, *args, **kwargs)
            except Exception as e:
                # Constraint: httpx and parsing exceptions log the full stack trace.
                # Business exceptions log only the message (it already has context, and
                # the stack trace would be frequent noise)
                if isinstance(e, (httpx.HTTPError, ValueError)):
                    print(f"{error_msg}: {e}\n{traceback.format_exc()}")
                else:
                    print(f"{error_msg}: {e}")
                return None

        return wrapper

    return decorator


@api_guard(raise_when_closed=True)
async def get_server_config(instance) -> Optional[Dict]:
    """Get the basic server configuration"""
    return await instance._execute_async_request("POST", "/config/server-base")


@api_guard(raise_when_closed=True)
async def get_agent_models(
    instance, mac_address: str, client_id: str, selected_module: Dict
) -> Optional[Dict]:
    """Get the agent model configuration"""
    return await instance._execute_async_request(
        "POST",
        "/config/agent-models",
        json={
            "macAddress": mac_address,
            "clientId": client_id,
            "selectedModule": selected_module,
        },
    )


@api_guard("Failed to get the replacement words")
async def get_correct_words(instance, mac_address: str) -> Optional[Dict]:
    """Get the agent's replacement words"""
    return await instance._execute_async_request(
        "POST", "/config/correct-words",
        json={"macAddress": mac_address}
    )


@api_guard("Failed to generate and save the chat summary")
async def generate_and_save_chat_summary(instance, session_id: str) -> Optional[Dict]:
    """Generate and save the chat summary (called in a daemon thread, returns None
    silently if the service is closed)"""
    return await instance._execute_async_request(
        "POST",
        f"/agent/chat-summary/{session_id}/save",
    )


@api_guard("Failed to generate and save the chat title")
async def generate_and_save_chat_title(instance, session_id: str) -> Optional[Dict]:
    """Generate and save the chat title (called in a daemon thread, returns None
    silently if the service is closed)"""
    return await instance._execute_async_request(
        "POST",
        f"/agent/chat-title/{session_id}/generate",
    )


@api_guard("TTS report failed")
async def report(
    instance, mac_address: str, session_id: str, chat_type: int, content: str, audio, report_time
) -> Optional[Dict]:
    """Report chat history asynchronously"""
    if not content:
        return None
    return await instance._execute_async_request(
        "POST",
        f"/agent/chat-history/report",
        json={
            "macAddress": mac_address,
            "sessionId": session_id,
            "chatType": chat_type,
            "content": content,
            "reportTime": report_time,
            "audioBase64": (
                base64.b64encode(audio).decode("utf-8") if audio else None
            ),
        },
    )


@api_guard("Address book lookup failed")
async def lookup_address_book(instance, caller_mac: str, nickname: str) -> Optional[Dict]:
    """Find the target device by nickname"""
    return await instance._execute_async_request(
        "GET",
        f"/device/address-book/lookup?callerMac={caller_mac}&nickname={nickname}",
    )


@api_guard("Failed to get the due reminders")
async def get_due_reminders(instance, mac_address: str) -> Optional[list]:
    """Get the reminders that the device must announce now"""
    return await instance._execute_async_request(
        "POST", "/config/reminder/due", json={"macAddress": mac_address}
    )


@api_guard("Failed to report the announced reminders")
async def mark_reminders_announced(instance, mac_address: str, ids: list) -> None:
    """Report that announcements started to play, which plans the next ones"""
    return await instance._execute_async_request(
        "POST",
        "/config/reminder/announced",
        json={"macAddress": mac_address, "ids": ids},
    )


@api_guard("Failed to get the open reminders")
async def get_open_reminders(instance, mac_address: str) -> Optional[list]:
    """Get the reminders of today that the user can still confirm"""
    return await instance._execute_async_request(
        "POST", "/config/reminder/open", json={"macAddress": mac_address}
    )


@api_guard("Failed to save the answer to a reminder")
async def answer_reminder(
    instance, mac_address: str, reminder_id: str, done: bool, minutes: int = 10
) -> Optional[bool]:
    """Save that a reminder is done, or that it comes again in some minutes. Returns
    False if it is no longer open"""
    return await instance._execute_async_request(
        "POST",
        "/config/reminder/answer",
        json={
            "macAddress": mac_address,
            "id": reminder_id,
            "done": done,
            "minutes": minutes,
        },
    )


def init_service(config):
    ManageApiClient(config)


def manage_api_http_safe_close():
    ManageApiClient.safe_close()
