from http import HTTPStatus

from httpx import AsyncClient


async def test_pagina_principal_e_assets_estaticos(client: AsyncClient) -> None:
    res_html = await client.get("/", headers={"Accept": "text/html"})
    assert res_html.status_code == HTTPStatus.OK
    assert "text/html" in res_html.headers["content-type"]
    assert "To-Do List" in res_html.text

    res_health = await client.get("/health")
    assert res_health.status_code == HTTPStatus.OK
    assert res_health.json()["status"] == "ok"

    res_css = await client.get("/static/styles.css")
    assert res_css.status_code == HTTPStatus.OK

    res_js = await client.get("/static/app.js")
    assert res_js.status_code == HTTPStatus.OK

    res_docs = await client.get("/docs")
    assert res_docs.status_code == HTTPStatus.OK
