import os
import asyncio
from config.config_loader import read_config, get_project_dir, load_config


default_config_file = "config.yaml"
config_file_valid = False


def check_config_file():
    global config_file_valid
    if config_file_valid:
        return
    """
    Simplified configuration check that only tells the user how the config files are
    used
    """
    custom_config_file = get_project_dir() + "data/." + default_config_file
    if not os.path.exists(custom_config_file):
        raise FileNotFoundError(
            "Could not find data/.config.yaml. Follow the tutorial and check that the file exists"
        )

    # Check whether the configuration is read from the API
    config = asyncio.run(load_config())
    if config.get("read_config_from_api", False):
        print("Reading the configuration from the API")
        old_config_origin = read_config(custom_config_file)
        if old_config_origin.get("selected_module") is not None:
            error_msg = "Your configuration file seems to contain both the console configuration and local settings:\n"
            error_msg += "\nWe suggest that you:\n"
            error_msg += "1. Copy config_from_api.yaml from the root directory to data and rename it to .config.yaml\n"
            error_msg += "2. Set the API address and key as described in the tutorial\n"
            raise ValueError(error_msg)
    config_file_valid = True
