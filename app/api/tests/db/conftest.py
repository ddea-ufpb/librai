import pytest

from librai_api.db import aplicar_schema, conectar


@pytest.fixture
def conn(tmp_path):
    c = conectar(tmp_path / "librai.db")
    aplicar_schema(c)
    yield c
    c.close()
