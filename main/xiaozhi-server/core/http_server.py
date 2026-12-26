import asyncio
from aiohttp import web
from config.logger import setup_logging
from config.placeholder import is_placeholder
from core.api.ota_handler import OTAHandler
from core.api.vision_handler import VisionHandler

TAG = __name__


class SimpleHttpServer:
    def __init__(self, config: dict):
        self.config = config
        self.logger = setup_logging()
        self.ota_handler = OTAHandler(config)
        self.vision_handler = VisionHandler(config)

    def _get_websocket_url(self, local_ip: str, port: int) -> str:
        """Get the WebSocket address

        Args:
            local_ip: local IP address
            port: port number

        Returns:
            str: WebSocket address
        """
        server_config = self.config["server"]
        websocket_config = server_config.get("websocket")

        if websocket_config and not is_placeholder(websocket_config):
            return websocket_config
        else:
            return f"ws://{local_ip}:{port}/xiaozhi/v1/"

    async def start(self):
        try:
            server_config = self.config["server"]
            read_config_from_api = self.config.get("read_config_from_api", False)
            host = server_config.get("ip", "0.0.0.0")
            port = int(server_config.get("http_port", 8003))

            if port:
                app = web.Application()

                if read_config_from_api:
                    from core.api.shared_mcp_handler import SharedMcpHandler

                    app.router.add_get('/internal/shared-mcp/catalog', SharedMcpHandler(self.config).get,
                                       allow_head=False)
                else:
                    # If the console is not enabled and only a single module runs, add
                    # the simple OTA endpoint, which sends the WebSocket address
                    app.add_routes(
                        [
                            web.get("/xiaozhi/ota/", self.ota_handler.handle_get),
                            web.post("/xiaozhi/ota/", self.ota_handler.handle_post),
                            web.options(
                                "/xiaozhi/ota/", self.ota_handler.handle_options
                            ),
                            # Download endpoint, only serves data/bin/*.bin
                            web.get(
                                "/xiaozhi/ota/download/{filename}",
                                self.ota_handler.handle_download,
                            ),
                            web.options(
                                "/xiaozhi/ota/download/{filename}",
                                self.ota_handler.handle_options,
                            ),
                        ]
                    )
                # Add routes
                app.add_routes(
                    [
                        web.get("/mcp/vision/explain", self.vision_handler.handle_get),
                        web.post(
                            "/mcp/vision/explain", self.vision_handler.handle_post
                        ),
                        web.options(
                            "/mcp/vision/explain", self.vision_handler.handle_options
                        ),
                    ]
                )

                # Run the service
                runner = web.AppRunner(app)
                await runner.setup()
                site = web.TCPSite(runner, host, port)
                await site.start()

                # Keep the service running
                while True:
                    await asyncio.sleep(3600)  # Check once every hour
        except Exception as e:
            self.logger.bind(tag=TAG).error(f"HTTP server failed to start: {e}")
            import traceback

            self.logger.bind(tag=TAG).error(f"Stack trace: {traceback.format_exc()}")
            raise
