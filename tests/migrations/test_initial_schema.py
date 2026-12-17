from io import StringIO
from pathlib import Path

from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory


def test_initial_schema_renders_without_application_type_references():
    config = Config()
    script_path = Path(__file__).resolve().parents[2] / 'alembic'
    config.set_main_option('script_location', str(script_path).replace('%', '%%'))
    scripts = ScriptDirectory.from_config(config)
    revision = scripts.get_revision('00fb94411744')
    assert revision is not None

    output = StringIO()
    context = MigrationContext.configure(
        dialect_name='postgresql',
        opts={'as_sql': True, 'output_buffer': output},
    )

    with Operations.context(context):
        revision.module.upgrade()

    sql = output.getvalue()
    assert sql.count('CREATE TABLE ') == 16
    assert 'config JSONB NOT NULL' in sql
    assert 'data TEXT NOT NULL' in sql
