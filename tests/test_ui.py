from http import HTTPStatus

from httpx import AsyncClient


async def test_web_ui_e_assets_estaticos(client: AsyncClient) -> None:
    res_ui = await client.get("/ui")
    assert res_ui.status_code == HTTPStatus.OK
    assert "text/html" in res_ui.headers["content-type"]
    assert "To-Do List" in res_ui.text

    res_css = await client.get("/static/styles.css")
    assert res_css.status_code == HTTPStatus.OK

    res_js = await client.get("/static/app.js")
    assert res_js.status_code == HTTPStatus.OK

    res_docs = await client.get("/docs")
    assert res_docs.status_code == HTTPStatus.OK
