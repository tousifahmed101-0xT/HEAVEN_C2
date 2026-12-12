"""
HAVEN ULTIMATE — Configuration Package
"""

from .listeners import load_listener_config, save_listener_config, get_listener_config
from .implants import (
    load_implant_config, save_implant_config, 
    get_implant_defaults, get_build_options,
    get_persistence_options, get_evasion_options, get_post_exploitation_options
)
from .certificates import (
    get_certificate_paths, get_certificate_path, get_key_path,
    certificate_exists, get_ca_certificate_path, get_ca_key_path
)
from .keys import (
    get_encryption_key, generate_encryption_key, 
    get_or_create_encryption_key, get_encryption_key_path,
    key_exists, rotate_encryption_key
)
from .profiles import (
    list_profiles, get_profile_path, profile_exists,
    load_profile, save_profile, delete_profile,
    get_default_profile_name, get_profile_names_with_default,
    validate_profile
)

__all__ = [
    # Listeners
    "load_listener_config",
    "save_listener_config",
    "get_listener_config",
    
    # Implants
    "load_implant_config",
    "save_implant_config",
    "get_implant_defaults",
    "get_build_options",
    "get_persistence_options",
    "get_evasion_options",
    "get_post_exploitation_options",
    
    # Certificates
    "get_certificate_paths",
    "get_certificate_path",
    "get_key_path",
    "certificate_exists",
    "get_ca_certificate_path",
    "get_ca_key_path",
    
    # Keys
    "get_encryption_key",
    "generate_encryption_key",
    "get_or_create_encryption_key",
    "get_encryption_key_path",
    "key_exists",
    "rotate_encryption_key",
    
    # Profiles
    "list_profiles",
    "get_profile_path",
    "profile_exists",
    "load_profile",
    "save_profile",
    "delete_profile",
    "get_default_profile_name",
    "get_profile_names_with_default",
    "validate_profile"
]
