import importlib
import pkgutil
from config.logger import setup_logging

TAG = __name__

logger = setup_logging()

def auto_import_modules(package_name):
    """
    Import all modules in a package automatically.

    Args:
        package_name (str): name of the package, such as 'functions'.
    """
    # Get the package path
    package = importlib.import_module(package_name)
    package_path = package.__path__

    # Go through all modules in the package
    for _, module_name, _ in pkgutil.iter_modules(package_path):
        # Import the module
        full_module_name = f"{package_name}.{module_name}"
        importlib.import_module(full_module_name)
        # logger.bind(tag=TAG).info(f"Module '{full_module_name}' loaded")