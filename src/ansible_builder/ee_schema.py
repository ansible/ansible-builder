import json
import os
from importlib.resources import files

from jsonschema import validate, SchemaError, ValidationError

from ansible_builder import constants
from ansible_builder.exceptions import DefinitionError


def _load_schema(version: int) -> dict:
    resource = files('ansible_builder').joinpath('schemas', f'ee_schema_v{version}.json')
    return json.loads(resource.read_text(encoding='utf-8'))


schema_v1 = _load_schema(1)
schema_v2 = _load_schema(2)
schema_v3 = _load_schema(3)


def validate_schema(ee_def: dict):
    schema_version = 1
    if 'version' in ee_def:
        try:
            schema_version = int(ee_def['version'])
        except ValueError as e:
            raise DefinitionError(f"Schema version not an integer: {ee_def['version']}") from e

    if schema_version not in (1, 2, 3):
        raise DefinitionError(f"Unsupported schema version: {schema_version}")

    try:
        if schema_version == 1:
            validate(instance=ee_def, schema=schema_v1)
        elif schema_version == 2:
            validate(instance=ee_def, schema=schema_v2)
        elif schema_version == 3:
            validate(instance=ee_def, schema=schema_v3)
    except (SchemaError, ValidationError) as e:
        raise DefinitionError(msg=e.message, path=e.absolute_schema_path) from e

    _handle_aliasing(ee_def)

    if schema_version >= 3:
        _handle_options_defaults(ee_def)


def _handle_aliasing(ee_def: dict):
    """
    Upgrade EE keys into standard keys across schema versions.

    Some EE keys are renamed across schema versions. So that we don't need to
    check schema version, or do some other hackery, in the builder code when
    accessing the values, just do the key name upgrades/aliasing here.
    """

    if 'additional_build_steps' in ee_def:
        # V1/V2 'prepend' == V3 'prepend_final'
        if 'prepend' in ee_def['additional_build_steps']:
            ee_def['additional_build_steps']['prepend_final'] = ee_def['additional_build_steps']['prepend']

        # V1/V2 'append' == V3 'append_final'
        if 'append' in ee_def['additional_build_steps']:
            ee_def['additional_build_steps']['append_final'] = ee_def['additional_build_steps']['append']


def _handle_options_defaults(ee_def: dict):
    """
    JSONSchema can document a "default" value, but it isn't used for validation.
    This method is used to set any default values for the "options" dictionary
    properties.
    """
    options = ee_def.setdefault('options', {})

    entrypoint_path = os.path.join(constants.FINAL_IMAGE_BIN_PATH, "entrypoint")

    options.setdefault('skip_ansible_check', False)
    options.setdefault('skip_pip_install', False)
    options.setdefault('relax_passwd_permissions', True)
    options.setdefault('workdir', '/runner')
    options.setdefault('package_manager_path', '/usr/bin/dnf')
    options.setdefault('container_init', {
        'package_pip': 'dumb-init==1.2.5',
        'entrypoint': f'["{entrypoint_path}", "dumb-init"]',
        'cmd': '["bash"]',
    })
    options.setdefault('user', '1000')
    options.setdefault('tags', [])
