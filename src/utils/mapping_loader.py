"""
Utility module for loading and managing type mappings.
Centralizes access to YAML mapping files and provides helper methods.
"""

import yaml
from typing import Dict, Optional
from pathlib import Path


class MappingLoader:
    """
    Centralized loader for source and target type mappings.
    Handles YAML parsing and caching for performance.
    """
    
    _instance = None  # Singleton instance
    _source_cache = {}
    _target_cache = {}
    _rules_path = None
    
    def __new__(cls, rules_base_path: str = None):
        """Singleton pattern - only one loader instance"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            if rules_base_path:
                cls._rules_path = Path(rules_base_path)
            else:
                # Auto-detect rules path
                current_dir = Path(__file__).parent.parent
                cls._rules_path = current_dir / "canonical_form" / "rules"
        
        return cls._instance
    
    @classmethod
    def load_source_mapping(cls, db_type: str) -> Dict:
        """
        Load source mapping for a database type.
        Uses cache if already loaded.
        
        Args:
            db_type: 'mssql', 'mysql', 'oracle', or 'postgres'
            
        Returns:
            Dictionary of type mappings
        """
        db_type = db_type.lower()
        
        if db_type in cls._source_cache:
            return cls._source_cache[db_type]
        
        mapping_file = cls._rules_path / "source_mappings" / f"{db_type}.yaml"
        
        if not mapping_file.exists():
            raise FileNotFoundError(f"Source mapping not found: {mapping_file}")
        
        with open(mapping_file, 'r') as f:
            mapping = yaml.safe_load(f) or {}
        
        cls._source_cache[db_type] = mapping
        return mapping
    
    @classmethod
    def load_target_mapping(cls, db_type: str) -> Dict:
        """
        Load target mapping for a database type.
        Uses cache if already loaded.
        
        Args:
            db_type: 'mssql', 'mysql', 'oracle', or 'postgres'
            
        Returns:
            Dictionary of type mappings
        """
        db_type = db_type.lower()
        
        if db_type in cls._target_cache:
            return cls._target_cache[db_type]
        
        mapping_file = cls._rules_path / "target_mappings" / f"{db_type}.yaml"
        
        if not mapping_file.exists():
            raise FileNotFoundError(f"Target mapping not found: {mapping_file}")
        
        with open(mapping_file, 'r') as f:
            mapping = yaml.safe_load(f) or {}
        
        cls._target_cache[db_type] = mapping
        return mapping
    
    @classmethod
    def get_canonical_type(cls, source_db_type: str, source_type: str) -> Optional[str]:
        """
        Get canonical type for a source type.
        
        Args:
            source_db_type: 'mssql', 'mysql', 'oracle', or 'postgres'
            source_type: Source database type (e.g., 'VARCHAR', 'INT')
            
        Returns:
            Canonical type or None if not found
        """
        mapping = cls.load_source_mapping(source_db_type)
        type_mapping = mapping.get(source_type.upper(), {})
        
        # Handle conditional rules - return first canonical type
        if 'rules' in type_mapping:
            for rule in type_mapping['rules']:
                if 'canonical' in rule:
                    return rule['canonical']
        
        return type_mapping.get('canonical')
    
    @classmethod
    def get_target_type(cls, target_db_type: str, canonical_type: str) -> Optional[str]:
        """
        Get target type for a canonical type.
        
        Args:
            target_db_type: 'mssql', 'mysql', 'oracle', or 'postgres'
            canonical_type: Canonical type (e.g., 'STRING', 'DECIMAL')
            
        Returns:
            Target type template or None if not found
        """
        mapping = cls.load_target_mapping(target_db_type)
        type_mapping = mapping.get(canonical_type.upper(), {})
        
        # Handle conditional rules - return first target type
        if 'rules' in type_mapping:
            for rule in type_mapping['rules']:
                if 'target' in rule:
                    return rule['target']
        
        return type_mapping.get('target')
    
    @classmethod
    def get_mapping_metadata(cls, source_db_type: str, source_type: str) -> Dict:
        """
        Get metadata for a source type (precision, scale, length, etc.)
        
        Args:
            source_db_type: Source database type
            source_type: Source column type
            
        Returns:
            Metadata dictionary
        """
        mapping = cls.load_source_mapping(source_db_type)
        type_mapping = mapping.get(source_type.upper(), {})
        return type_mapping.get('metadata', {})
    
    @classmethod
    def get_all_supported_source_types(cls, db_type: str) -> list:
        """Get all supported source types for a database"""
        mapping = cls.load_source_mapping(db_type)
        return list(mapping.keys())
    
    @classmethod
    def get_all_supported_canonical_types(cls) -> list:
        """Get all canonical types (unique across all source mappings)"""
        canonical_types = set()
        
        for db_type in ['mssql', 'mysql', 'oracle', 'postgres']:
            mapping = cls.load_source_mapping(db_type)
            for type_mapping in mapping.values():
                if 'canonical' in type_mapping:
                    canonical_types.add(type_mapping['canonical'])
                elif 'rules' in type_mapping:
                    for rule in type_mapping['rules']:
                        if 'canonical' in rule:
                            canonical_types.add(rule['canonical'])
        
        return sorted(list(canonical_types))
    
    @classmethod
    def clear_cache(cls) -> None:
        """Clear all cached mappings"""
        cls._source_cache.clear()
        cls._target_cache.clear()


def get_mapping_info(source_db_type: str, source_type: str, target_db_type: str) -> Dict:
    """
    Convenience function to get complete mapping info for a type conversion.
    
    Args:
        source_db_type: Source database type
        source_type: Source column type
        target_db_type: Target database type
        
    Returns:
        Dictionary with source, canonical, and target type information
    """
    loader = MappingLoader()
    
    source_mapping = loader.load_source_mapping(source_db_type).get(source_type.upper(), {})
    canonical_type = source_mapping.get('canonical')
    
    if not canonical_type:
        return {
            'source_type': source_type,
            'canonical_type': None,
            'target_type': None,
            'error': f"Source type {source_type} not found in {source_db_type} mappings"
        }
    
    target_mapping = loader.load_target_mapping(target_db_type).get(canonical_type, {})
    target_type = target_mapping.get('target', canonical_type)
    
    return {
        'source_type': source_type,
        'source_db': source_db_type,
        'canonical_type': canonical_type,
        'target_type': target_type,
        'target_db': target_db_type,
        'source_metadata': source_mapping.get('metadata', {}),
        'target_metadata': target_mapping.get('metadata', {}),
        'source_warning': source_mapping.get('warning'),
        'target_warning': target_mapping.get('warning')
    }
