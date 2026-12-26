import functools
import ssl

import httpx

from core.providers.asr.executor import run_in_cpu_pool

CONNECT_TIMEOUT = 5.0
READ_TIMEOUT = 20.0
TOKEN_TIMEOUT = 3.0


@functools.lru_cache(maxsize=1)
def _get_ssl_context() -> ssl.SSLContext:
    """httpx trusts only certifi by default. Add the system trust store to support
    private CAs."""
    ctx = httpx.create_ssl_context()
    ctx.load_default_certs()
    return ctx


class AsyncHttpClientMixin:
    _http_client = None
    _http_closed = False
    _http_follow_redirects = True

    async def _get_http_client(self) -> httpx.AsyncClient:
        if self._http_closed:
            raise RuntimeError("The HTTP client is closed")
        if self._http_client is None:
            # Loading certificates the first time is slow, so do it in a thread to avoid
            # blocking the event loop
            verify = await run_in_cpu_pool(_get_ssl_context)
            if self._http_closed:
                raise RuntimeError("The HTTP client is closed")
            if self._http_client is None:
                self._http_client = httpx.AsyncClient(
                    timeout=httpx.Timeout(READ_TIMEOUT, connect=CONNECT_TIMEOUT),
                    follow_redirects=self._http_follow_redirects,
                    verify=verify,
                    limits=httpx.Limits(
                        max_connections=4, max_keepalive_connections=2
                    ),
                )
        return self._http_client

    async def _close_http_client(self) -> None:
        self._http_closed = True
        client, self._http_client = self._http_client, None
        if client is not None and not client.is_closed:
            await client.aclose()
