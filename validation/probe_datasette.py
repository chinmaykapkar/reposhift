"""Real Datasette endpoints over a fixed, local SQLite database."""

import asyncio
import os
from importlib.metadata import version

import pytest
from datasette.app import Datasette

CASES = {
    "catalog": "/catalog/products.json?_shape=array&_sort=id",
    "filter": "/catalog/products.json?category=book&_shape=array&_sort=id",
    "single": "/catalog/products/2.json?_shape=array",
    "empty": "/catalog/products.json?category=other&_shape=array",
    "descending": "/catalog/products.json?_sort_desc=id&_shape=array&_size=2",
    "versions": "/-/versions.json",
}


async def fetch(path):
    ds = Datasette(["catalog.db"])
    return await ds.client.get(path)


@pytest.mark.parametrize("label", CASES)
def test_response(label, reposhift):
    assert version("datasette") == os.environ["RELEASE"]
    response = asyncio.run(fetch(CASES[label]))
    assert response.status_code == 200
    assert response.json() is not None
    reposhift(label, response)
