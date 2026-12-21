import json
from importlib.resources import files

import pytest

from ansible_builder import ee_schema


@pytest.mark.parametrize('version', (1, 2, 3))
def test_standalone_schema(version, mocker):
    resource = files('ansible_builder').joinpath('schemas', f'ee_schema_v{version}.json')
    schema = json.loads(resource.read_text(encoding='utf-8'))
    assert schema == getattr(ee_schema, f'schema_v{version}')

    validate = mocker.spy(ee_schema, 'validate')
    definition = {'version': version}
    ee_schema.validate_schema(definition)
    validate.assert_called_once_with(instance=definition, schema=schema)
