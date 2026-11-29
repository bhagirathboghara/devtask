"""Storage package: persistence of the task collection."""
from devtask.storage.json_repository import (SCHEMA_VERSION,
                                             JsonTaskRepository,
                                             default_data_file)

__all__ = ["JsonTaskRepository", "SCHEMA_VERSION", "default_data_file"]
