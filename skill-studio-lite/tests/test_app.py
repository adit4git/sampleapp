import os, shutil
from streamlit.testing.v1 import AppTest

ROOT = os.path.dirname(os.path.dirname(__file__))


def fresh():
    db = os.path.join(ROOT, "data", "studio.db")
    if os.path.exists(db):
        os.remove(db)
    return AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=60)


def test_pages_render_and_flow():
    at = fresh().run()
    assert not at.exception
    # load the brokerage sample into the form
    at.selectbox(key="start_from").set_value("brokerage-transition-assessment").run()
    at.button[0].click().run()
    assert at.text_input(key="f_name").value == "Brokerage transition assessment"
    assert not at.exception
    assert any("blocking" in t.label for t in at.tabs)
    for page in ["My skills", "Review queue", "Registry", "Audit log"]:
        at.radio(key="page").set_value(page).run()
        assert not at.exception, page
    # an empty new skill asks for a name
    at.radio(key="page").set_value("Create or edit a skill").run()
    at.button[1].click().run()
    assert any("Give the skill a name" in i.value for i in at.info)
