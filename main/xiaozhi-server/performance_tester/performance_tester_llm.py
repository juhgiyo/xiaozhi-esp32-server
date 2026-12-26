import asyncio
import logging
import os
import statistics
import time
import concurrent.futures
from typing import Dict, Optional
import yaml
import aiohttp
from tabulate import tabulate
from core.utils.llm import create_instance as create_llm_instance
from config.placeholder import is_placeholder
from config.settings import load_config

# Set the global log level to WARNING to hide INFO logs
logging.basicConfig(level=logging.WARNING)

description = "Large language model performance test"


# LLM providers put this in the reply when the service fails, for example
# "[Service error]"
SERVICE_ERROR_MARK = "service error]"


class LLMPerformanceTester:
    def __init__(self, config):
        self.config = config
        # Use test content that is closer to real agent use, including the system prompt
        self.system_prompt = self._load_system_prompt()
        self.test_sentences = self.config.get("module_test", {}).get(
            "test_sentences",
            [
                "Hi, I'm not in a good mood today. Can you cheer me up?",
                "What's the weather like tomorrow?",
                "I'd like to hear a funny story. Can you tell me one?",
                "What time is it? What day of the week is it today?",
                "Set an alarm for 8 a.m. tomorrow to remind me of a meeting",
            ],
        )
        self.results = {}

    def _load_system_prompt(self) -> str:
        """Load the system prompt"""
        try:
            prompt_file = os.path.join(
                os.path.dirname(os.path.dirname(__file__)), self.config.get("prompt_template", "agent-base-prompt.txt")
            )
            with open(prompt_file, "r", encoding="utf-8") as f:
                content = f.read()
                # Replace the template variables with test values
                content = content.replace(
                    "{{base_prompt}}", "You are Xiaozhi, a smart and lovable AI assistant"
                )
                content = content.replace("{{language}}", "English")
                content = content.replace(
                    "{{emojiList}}", "😀,😃,😄,😁,😊,😍,🤔,😮,😱,😢,😭,😴,😵,🤗,🙄"
                )
                content = content.replace("{{current_time}}", "12:30")
                content = content.replace("{{today_date}}", "2024-08-17")
                content = content.replace("{{today_weekday}}", "Saturday")
                content = content.replace("{{lunar_date}}", "Year of the Dragon (2024), month 7, day 14")
                content = content.replace("{{local_address}}", "Beijing")
                content = content.replace("{{weather_info}}", "Sunny today, 25-32℃")
                return content
        except Exception as e:
            print(f"Could not load the system prompt file: {e}")
            return "You are Xiaozhi, a smart and lovable AI assistant. Reply to the user in a warm and friendly tone."

    def _collect_response_sync(self, llm, messages, llm_name, sentence_start):
        """Helper that collects the response data synchronously"""
        chunks = []
        first_token_received = False
        first_token_time = None

        try:
            response_generator = llm.response("perf_test", messages)
            chunk_count = 0
            for chunk in response_generator:
                chunk_count += 1
                # After every few chunks, check whether to stop
                if chunk_count % 10 == 0:
                    # Exit early by checking whether the current thread is marked as
                    # interrupted
                    import threading

                    if (
                        threading.current_thread().ident
                        != threading.main_thread().ident
                    ):
                        # If this is not the main thread, check whether to stop
                        pass

                # Check whether the chunk contains an error message
                chunk_str = str(chunk)
                if (
                    SERVICE_ERROR_MARK in chunk_str.lower()
                    or "502" in chunk_str.lower()
                ):
                    error_msg = chunk_str.lower()
                    print(f"{llm_name} response contains an error message: {error_msg}")
                    # Raise an exception with the error message
                    raise Exception(chunk_str)

                if not first_token_received and chunk.strip() != "":
                    first_token_time = time.time() - sentence_start
                    first_token_received = True
                    print(f"{llm_name} first token: {first_token_time:.3f}s")
                chunks.append(chunk)
        except Exception as e:
            # More detailed error information
            error_msg = str(e).lower()
            print(f"{llm_name} error while collecting the response: {error_msg}")
            # For 502 or network errors, raise the exception for the caller to handle
            if (
                "502" in error_msg
                or "bad gateway" in error_msg
                or "error code: 502" in error_msg
                or SERVICE_ERROR_MARK in error_msg
            ):
                raise e
            # For other errors, partial results can be returned
            return chunks, first_token_time

        return chunks, first_token_time

    async def _check_ollama_service(self, base_url: str, model_name: str) -> bool:
        """Check the Ollama service asynchronously (accepts a base_url with /v1 or a
        complete endpoint)"""
        base_url = base_url.strip().rstrip("/")
        if base_url.endswith("/chat/completions"):
            base_url = base_url[: -len("/chat/completions")].rstrip("/")
        if base_url.endswith("/v1"):
            base_url = base_url[: -len("/v1")].rstrip("/")
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(f"{base_url}/api/version") as response:
                    if response.status != 200:
                        print(f"Ollama service is not running or cannot be reached: {base_url}")
                        return False
                async with session.get(f"{base_url}/api/tags") as response:
                    if response.status == 200:
                        data = await response.json()
                        models = data.get("models", [])
                        if not any(model["name"] == model_name for model in models):
                            print(
                                f"Ollama model {model_name} not found. Download it first with `ollama pull {model_name}`"
                            )
                            return False
                    else:
                        print("Could not get the Ollama model list")
                        return False
                return True
            except Exception as e:
                print(f"Could not connect to the Ollama service: {str(e)}")
                return False

    async def _test_single_sentence(
        self, llm_name: str, llm, sentence: str
    ) -> Optional[Dict]:
        """Test the performance on one sentence"""
        try:
            print(f"{llm_name} starting test: {sentence[:20]}...")
            sentence_start = time.time()
            first_token_received = False
            first_token_time = None

            # Build messages that include the system prompt
            messages = [
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": sentence},
            ]

            # Use asyncio.wait_for for the timeout
            try:
                loop = asyncio.get_event_loop()
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    # Create the task that collects the response
                    future = executor.submit(
                        self._collect_response_sync,
                        llm,
                        messages,
                        llm_name,
                        sentence_start,
                    )

                    # Use asyncio.wait_for for the timeout
                    try:
                        response_chunks, first_token_time = await asyncio.wait_for(
                            asyncio.wrap_future(future), timeout=10.0
                        )
                    except asyncio.TimeoutError:
                        print(f"{llm_name} test timed out (10 seconds), skipped")
                        # Force the future to be canceled
                        future.cancel()
                        # Wait briefly so the thread pool task can respond to the
                        # cancellation
                        try:
                            await asyncio.wait_for(
                                asyncio.wrap_future(future), timeout=1.0
                            )
                        except (
                            asyncio.TimeoutError,
                            concurrent.futures.CancelledError,
                            Exception,
                        ):
                            # Ignore all exceptions so the program keeps running
                            pass
                        return None

            except Exception as timeout_error:
                print(f"{llm_name} processing error: {timeout_error}")
                return None

            response_time = time.time() - sentence_start
            print(f"{llm_name} response finished: {response_time:.3f}s")

            return {
                "name": llm_name,
                "type": "llm",
                "first_token_time": first_token_time,
                "response_time": response_time,
            }
        except Exception as e:
            error_msg = str(e).lower()
            # Check whether this is a 502 or network error
            if (
                "502" in error_msg
                or "bad gateway" in error_msg
                or "error code: 502" in error_msg
            ):
                print(f"{llm_name} returned a 502 error, skipping the test")
                return {
                    "name": llm_name,
                    "type": "llm",
                    "errors": 1,
                    "error_type": "502 network error",
                }
            print(f"{llm_name} sentence test failed: {str(e)}")
            return None

    async def _test_llm(self, llm_name: str, config: Dict) -> Dict:
        """Test the performance of one LLM asynchronously"""
        try:
            # For Ollama, skip the api_key check and handle it separately
            if llm_name == "OllamaLLM" or str(config.get("type", "")).lower() == "ollama":
                base_url = config.get("base_url", "http://localhost:11434")
                model_name = config.get("model_name")
                if not model_name:
                    print("Ollama has no model_name configured")
                    return {
                        "name": llm_name,
                        "type": "llm",
                        "errors": 1,
                        "error_type": "Network error",
                    }

                if not await self._check_ollama_service(base_url, model_name):
                    return {
                        "name": llm_name,
                        "type": "llm",
                        "errors": 1,
                        "error_type": "Network error",
                    }
            else:
                if "api_key" in config and (
                    is_placeholder(config["api_key"])
                    or any(x in config["api_key"] for x in ["placeholder", "sk-xxx"])
                ):
                    print(f"Skipping an LLM that is not configured: {llm_name}")
                    return {
                        "name": llm_name,
                        "type": "llm",
                        "errors": 1,
                        "error_type": "Configuration error",
                    }

            # Get the actual type (compatible with old configurations)
            module_type = config.get("type", llm_name)
            llm = create_llm_instance(module_type, config)

            # Always use UTF-8
            test_sentences = [
                s.encode("utf-8").decode("utf-8") for s in self.test_sentences
            ]

            # Create the test tasks for all sentences
            sentence_tasks = []
            for sentence in test_sentences:
                sentence_tasks.append(
                    self._test_single_sentence(llm_name, llm, sentence)
                )

            # Run all sentence tests concurrently and handle possible exceptions
            sentence_results = await asyncio.gather(
                *sentence_tasks, return_exceptions=True
            )

            # Process the results, filtering out exceptions and None
            valid_results = []
            for result in sentence_results:
                if isinstance(result, dict) and result is not None:
                    valid_results.append(result)
                elif isinstance(result, Exception):
                    error_msg = str(result).lower()
                    if "502" in error_msg or "bad gateway" in error_msg:
                        print(f"{llm_name} returned a 502 error, skipping this sentence")
                        return {
                            "name": llm_name,
                            "type": "llm",
                            "errors": 1,
                            "error_type": "502 network error",
                        }
                    else:
                        print(f"{llm_name} sentence test error: {result}")

            if not valid_results:
                print(f"{llm_name} has no valid data, there may be a network problem or a configuration error")
                return {
                    "name": llm_name,
                    "type": "llm",
                    "errors": 1,
                    "error_type": "Network error",
                }

            # Check the number of valid results. Too few means the test failed
            if len(valid_results) < len(test_sentences) * 0.3:  # At least a 30% success rate is needed
                print(
                    f"{llm_name} has too few successful sentences ({len(valid_results)}/{len(test_sentences)}), the network may be unstable or the API may have a problem"
                )
                return {
                    "name": llm_name,
                    "type": "llm",
                    "errors": 1,
                    "error_type": "Network error",
                }

            first_token_times = [
                r["first_token_time"]
                for r in valid_results
                if r.get("first_token_time")
            ]
            response_times = [r["response_time"] for r in valid_results]

            # Filter out outliers (more than 3 standard deviations away)
            if len(response_times) > 1:
                mean = statistics.mean(response_times)
                stdev = statistics.stdev(response_times)
                filtered_times = [t for t in response_times if t <= mean + 3 * stdev]
            else:
                filtered_times = response_times

            return {
                "name": llm_name,
                "type": "llm",
                "avg_response": sum(response_times) / len(response_times),
                "avg_first_token": (
                    sum(first_token_times) / len(first_token_times)
                    if first_token_times
                    else 0
                ),
                "success_rate": f"{len(valid_results)}/{len(test_sentences)}",
                "errors": 0,
            }
        except Exception as e:
            error_msg = str(e).lower()
            if "502" in error_msg or "bad gateway" in error_msg:
                print(f"LLM {llm_name} returned a 502 error, skipping the test")
            else:
                print(f"LLM {llm_name} test failed: {str(e)}")
            error_type = "Network error"
            if "timeout" in str(e).lower():
                error_type = "Connection timed out"
            return {
                "name": llm_name,
                "type": "llm",
                "errors": 1,
                "error_type": error_type,
            }

    def _print_results(self):
        """Print the test results"""
        print("\n" + "=" * 50)
        print("LLM performance test results")
        print("=" * 50)

        if not self.results:
            print("No test results available")
            return

        headers = ["Model", "Average response time (s)", "Time to first token (s)", "Success rate", "Status"]
        table_data = []

        # Collect all data and group it
        valid_results = []
        error_results = []

        for name, data in self.results.items():
            if data["errors"] == 0:
                # Normal results
                avg_response = f"{data['avg_response']:.3f}"
                avg_first_token = (
                    f"{data['avg_first_token']:.3f}"
                    if data["avg_first_token"] > 0
                    else "-"
                )
                success_rate = data.get("success_rate", "N/A")
                status = "✅ OK"

                # Keep the value used for sorting
                first_token_value = (
                    data["avg_first_token"]
                    if data["avg_first_token"] > 0
                    else float("inf")
                )

                valid_results.append(
                    {
                        "name": name,
                        "avg_response": avg_response,
                        "avg_first_token": avg_first_token,
                        "success_rate": success_rate,
                        "status": status,
                        "sort_key": first_token_value,
                    }
                )
            else:
                # Failed results
                avg_response = "-"
                avg_first_token = "-"
                success_rate = "0/5"

                # Get the specific error type
                error_type = data.get("error_type", "Network error")
                status = f"❌ {error_type}"

                error_results.append(
                    [name, avg_response, avg_first_token, success_rate, status]
                )

        # Sort by time to first token in ascending order
        valid_results.sort(key=lambda x: x["sort_key"])

        # Convert the sorted valid results to table rows
        for result in valid_results:
            table_data.append(
                [
                    result["name"],
                    result["avg_response"],
                    result["avg_first_token"],
                    result["success_rate"],
                    result["status"],
                ]
            )

        # Add the failed results at the end of the table
        table_data.extend(error_results)

        print(tabulate(table_data, headers=headers, tablefmt="grid"))
        print("\nAbout this test:")
        print("- Test content: agent conversations with the complete system prompt")
        print("- Timeout: at most 10 seconds per request")
        print("- Error handling: models with 502 errors and network errors are skipped")
        print("- Success rate: sentences answered / total sentences tested")
        print("\nTest finished!")

    async def run(self):
        """Run the full asynchronous test"""
        print("Looking for available LLM modules...")

        # Create all test tasks
        all_tasks = []

        # LLM test tasks
        if self.config.get("LLM") is not None:
            for llm_name, config in self.config.get("LLM", {}).items():
                # Check that the configuration is valid
                if llm_name == "CozeLLM":
                    if is_placeholder(config.get("bot_id")) or is_placeholder(
                        config.get("user_id")
                    ):
                        print(f"LLM {llm_name} has no bot_id/user_id configured, skipped")
                        continue
                elif "api_key" in config and (
                    is_placeholder(config["api_key"])
                    or any(x in config["api_key"] for x in ["placeholder", "sk-xxx"])
                ):
                    print(f"LLM {llm_name} has no api_key configured, skipped")
                    continue

                # For Ollama, check the service first
                if llm_name == "OllamaLLM" or str(config.get("type", "")).lower() == "ollama":
                    base_url = config.get("base_url", "http://localhost:11434")
                    model_name = config.get("model_name")
                    if not model_name:
                        print("Ollama has no model_name configured")
                        continue

                    if not await self._check_ollama_service(base_url, model_name):
                        continue

                print(f"Added LLM test task: {llm_name}")
                all_tasks.append(self._test_llm(llm_name, config))

        print(f"\nFound {len(all_tasks)} available LLM modules")
        print("\nTesting all modules concurrently...\n")

        # Run all test tasks concurrently, each with its own timeout
        async def test_with_timeout(task, timeout=30):
            """Add a timeout to each test task"""
            try:
                return await asyncio.wait_for(task, timeout=timeout)
            except asyncio.TimeoutError:
                print(f"Test task timed out ({timeout} seconds), skipped")
                return {
                    "name": "Unknown",
                    "type": "llm",
                    "errors": 1,
                    "error_type": "Connection timed out",
                }
            except Exception as e:
                print(f"Test task error: {str(e)}")
                return {
                    "name": "Unknown",
                    "type": "llm",
                    "errors": 1,
                    "error_type": "Network error",
                }

        # Wrap each task with a timeout
        protected_tasks = [test_with_timeout(task) for task in all_tasks]

        # Run all test tasks concurrently
        all_results = await asyncio.gather(*protected_tasks, return_exceptions=True)

        # Process the results
        for result in all_results:
            if isinstance(result, dict):
                if result.get("errors") == 0:
                    self.results[result["name"]] = result
                else:
                    # Record errors as well, to show the failed status
                    if result.get("name") != "Unknown":
                        self.results[result["name"]] = result
            elif isinstance(result, Exception):
                print(f"Error while processing a test result: {str(result)}")

        # Print the results
        print("\nGenerating the test report...")
        self._print_results()


async def main():
    config = await load_config()
    tester = LLMPerformanceTester(config)
    await tester.run()


if __name__ == "__main__":
    asyncio.run(main())
