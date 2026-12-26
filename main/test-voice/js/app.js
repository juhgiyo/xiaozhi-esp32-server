// Main entry of the application
import { log } from './utils/logger.js';
import { getUIController } from './ui/controller.js';
import { getAudioPlayer } from './core/audio/player.js';
import { initMcpTools } from './core/mcp/tools.js';

// Application class
class App {
    constructor() {
        this.uiController = null;
        this.audioPlayer = null;
    }

    // Initialize the application
    async init() {
        log('Initializing the application...', 'info');

        // Initialize the UI controller
        this.uiController = getUIController();
        this.uiController.init();

        // Initialize the audio player (raw PCM)
        this.audioPlayer = getAudioPlayer();
        await this.audioPlayer.start();

        // Initialize the MCP tools
        initMcpTools();

        log('Application initialized', 'success');
    }
}

// Create and start the application
const app = new App();

// Initialize after the DOM is loaded
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => app.init());
} else {
    app.init();
}

export default app;
