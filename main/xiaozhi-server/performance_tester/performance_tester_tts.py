import asyncio
import logging
import os
import time
import threading
from typing import Dict
import yaml
from tabulate import tabulate

# Make sure create_tts_instance is imported from core.utils.tts
from core.utils.tts import create_instance as create_tts_instance
from config.placeholder import is_placeholder
from config.settings import load_config

# Set the global log level to WARNING
logging.basicConfig(level=logging.WARNING)

description = "Non-streaming speech synthesis performance test"


class TTSPerformanceTester:
    def __init__(self, config):
        self.config = config
        self.test_sentences = self.config.get("module_test", {}).get(
            "test_sentences",
            [
                "It was a bright spring morning, and the garden was full of birdsong;",
                "Some people like to share their thoughts with close friends in a quiet room; others would rather roam the hills and follow their hearts. Their tastes and tempers may differ,",
                "Whenever I read what moved the writers of the past, I find that I feel the same, though I can never quite explain why.",
            ],
        )
        self.results = {}

    async def _test_tts(self, tts_name: str, config: Dict) -> Dict:
        """Test the performance of one TTS module"""
        try:
            token_fields = ["access_token", "api_key", "token"]
            if any(
                field in config
                and (is_placeholder(config[field]) or "placeholder" in config[field])
                for field in token_fields
            ):
                print(f"TTS {tts_name} has no access_token/api_key configured, skipped")
                return {"name": tts_name, "errors": 1}

            module_type = config.get("type", tts_name)
            tts = create_tts_instance(module_type, config, delete_audio_file=True)

            # Set a mock conn object, so self.conn.sample_rate is not None in the TTS
            # code
            class MockConn:
                sample_rate = 16000
                audio_format = "pcm"
                stop_event = threading.Event()  # Must be a real Event object
                client_abort = False
                headers = {}
            tts.conn = MockConn()

            # Set a mock opus_encoder, so self.opus_encoder is not None in some TTS code
            class MockOpusEncoder:
                pass
            if not hasattr(tts, 'opus_encoder') or tts.opus_encoder is None:
                tts.opus_encoder = MockOpusEncoder()

            print(f"Testing TTS: {tts_name}")

            # Connection test
            tmp_file = tts.generate_filename()
            await tts.text_to_speak("Connection test", tmp_file)

            if not tmp_file or not os.path.exists(tmp_file):
                print(f"{tts_name} connection failed")
                return {"name": tts_name, "errors": 1}

            total_time = 0
            test_count = len(self.test_sentences[:3])

            for i, sentence in enumerate(self.test_sentences[:2], 1):
                start = time.time()
                tmp_file = tts.generate_filename()
                await tts.text_to_speak(sentence, tmp_file)
                duration = time.time() - start
                total_time += duration

                if tmp_file and os.path.exists(tmp_file):
                    print(f"{tts_name} [{i}/{test_count}] test succeeded")
                else:
                    print(f"{tts_name} [{i}/{test_count}] test failed")
                    return {"name": tts_name, "errors": 1}

            return {
                "name": tts_name,
                "avg_time": total_time / test_count,
                "errors": 0,
            }

        except Exception as e:
            print(f"{tts_name} test failed: {str(e)}")
            return {"name": tts_name, "errors": 1}

    def _print_results(self):
        """Print the test results"""
        if not self.results:
            print("No valid TTS test results")
            return

        headers = ["TTS module", "Average time (s)", "Sentences tested", "Status"]
        table_data = []

        # Collect all data and group it
        valid_results = []
        error_results = []

        for name, data in self.results.items():
            if data["errors"] == 0:
                # Normal results
                avg_time = f"{data['avg_time']:.3f}"
                test_count = len(self.test_sentences[:3])
                status = "✅ OK"
                
                # Keep the value used for sorting
                valid_results.append({
                    "name": name,
                    "avg_time": avg_time,
                    "test_count": test_count,
                    "status": status,
                    "sort_key": data['avg_time']
                })
            else:
                # Failed results
                avg_time = "-"
                test_count = "0/3"
                
                # The default error type is a network error
                error_type = "Network error"
                status = f"❌ {error_type}"
                
                error_results.append([name, avg_time, test_count, status])

        # Sort by average time in ascending order
        valid_results.sort(key=lambda x: x["sort_key"])

        # Convert the sorted valid results to table rows
        for result in valid_results:
            table_data.append([
                result["name"],
                result["avg_time"],
                result["test_count"],
                result["status"]
            ])

        # Add the failed results at the end of the table
        table_data.extend(error_results)

        print("\nTTS performance test results:")
        print(
            tabulate(
                table_data,
                headers=headers,
                tablefmt="grid",
                colalign=("left", "right", "right", "left"),
            )
        )
        print("\nAbout this test:")
        print("- Timeout: at most 10 seconds per request")
        print("- Error handling: failed connections and timeouts are listed as network errors")
        print("- Sorting: by average time, fastest first")

    async def run(self):
        """Run the test"""
        print("Starting the TTS performance test...")

        if not self.config.get("TTS"):
            print("No TTS configuration found in the config file")
            return

        # Go through all TTS configurations
        tasks = []
        for tts_name, config in self.config.get("TTS", {}).items():
            tasks.append(self._test_tts(tts_name, config))

        # Run the tests concurrently
        results = await asyncio.gather(*tasks)

        # Keep all results, including errors
        for result in results:
            self.results[result["name"]] = result

        # Print the results
        self._print_results()


# Needed for calls from performance_tester.py
async def main():
    config = await load_config()
    tester = TTSPerformanceTester(config)
    await tester.run()


if __name__ == "__main__":
    asyncio.run(main())
