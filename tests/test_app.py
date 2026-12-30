from pathlib import Path
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parent.parent / "app.py")


def test_app_shows_the_thesis_result_and_updates():
    at = AppTest.from_file(APP, default_timeout=20).run()
    assert not at.exception and at.metric[0].value == "22%" and not at.warning     # Tesco, 4 and 4
    at.radio[0].set_value("SuperValu"); at.radio[1].set_value(3); at.radio[2].set_value(3).run()
    assert not at.exception and at.metric[0].value == "57%" and len(at.warning) == 1
