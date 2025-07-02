from abc import ABC, abstractmethod


class AbstractExporter(ABC):
    """
    Abstract base class for all exporters that extract values from completed deployments.
    """

    @classmethod
    @abstractmethod
    def extract(cls, completed_command) -> str:
        """
        Extract export value from a completed deployment.
        
        Args:
            completed_command: The completed Digest command object
            
        Returns:
            The extracted export value as a string
            
        Raises:
            ExportingVariableError: If the export value cannot be extracted
        """
        pass

    @classmethod
    @abstractmethod
    def get_export_type(cls) -> str:
        """
        Get the export type identifier for this exporter.
        
        Returns:
            The export type string used for registration and lookup
        """
        pass