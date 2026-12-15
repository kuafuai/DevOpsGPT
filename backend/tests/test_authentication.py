import importlib.util
import json
import os
from pathlib import Path
import sys

import pytest
import yaml
from flask import Flask
from flask.sessions import SecureCookieSessionInterface


ROOT = Path(__file__).resolve().parents[2]
OLD_PUBLIC_KEY = "Es" + "*lsnGptDevOps"


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    previous_module = sys.modules.get(name)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        if previous_module is None:
            sys.modules.pop(name, None)
        else:
            sys.modules[name] = previous_module
    return module


def write_config(tmp_path, secret="", auto_login=False, host="127.0.0.1"):
    config = yaml.safe_load((ROOT / "env.yaml.tpl").read_text(encoding="utf-8"))
    config.update({
        "APP_SECRET_KEY": secret,
        "AUTO_LOGIN": auto_login,
        "BACKEND_HOST": host,
        "USERS": json.dumps({"demo_user": "a-test-only-password"}),
    })
    (tmp_path / "env.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")
    os.environ["DEVOPSGPT_CONFIG"] = str(tmp_path / "env.yaml")


def load_config(tmp_path, secret="", auto_login=False, host="127.0.0.1", name="test_config", reset=True):
    if reset:
        write_config(tmp_path, secret, auto_login, host)
    return load_module(name, ROOT / "backend" / "config.py")


def signed_cookie(secret, identity):
    app = Flask("test-cookie")
    app.secret_key = secret
    serializer = SecureCookieSessionInterface().get_signing_serializer(app)
    return serializer.dumps(identity)


def test_empty_secret_is_randomly_generated_and_reused(tmp_path, monkeypatch):
    (tmp_path / "i18n").symlink_to(ROOT / "i18n", target_is_directory=True)
    monkeypatch.setenv("DEVOPSGPT_CONFIG", str(tmp_path / "env.yaml"))
    first = load_config(tmp_path)
    second = load_config(tmp_path, name="test_config_reloaded", reset=False)

    assert len(first.APP_SECRET_KEY) >= 48
    assert first.APP_SECRET_KEY != OLD_PUBLIC_KEY
    assert second.APP_SECRET_KEY == first.APP_SECRET_KEY
    assert second.BACKEND_HOST == "127.0.0.1"
    assert second.AUTO_LOGIN is False


def test_public_legacy_secret_refuses_to_start(tmp_path, monkeypatch):
    (tmp_path / "i18n").symlink_to(ROOT / "i18n", target_is_directory=True)
    monkeypatch.setenv("DEVOPSGPT_CONFIG", str(tmp_path / "env.yaml"))
    with pytest.raises(SystemExit):
        load_config(tmp_path, secret=OLD_PUBLIC_KEY)


def test_auto_login_cannot_listen_on_all_interfaces(tmp_path, monkeypatch):
    (tmp_path / "i18n").symlink_to(ROOT / "i18n", target_is_directory=True)
    monkeypatch.setenv("DEVOPSGPT_CONFIG", str(tmp_path / "env.yaml"))
    with pytest.raises(SystemExit):
        load_config(tmp_path, auto_login=True, host="0.0.0.0")


def test_user_validator_rejects_forged_or_stale_identities():
    sys.modules["config"] = type("Config", (), {
        "USERS": {"alice": "a-test-only-password"},
        "GRADE": "base",
    })
    try:
        user_module = load_module(
            "test_devopsgpt_user", ROOT / "backend" / "app" / "models" / "user.py"
        )
        assert user_module.User.getAuthenticatedUser("alice", 1)
        assert not user_module.User.getAuthenticatedUser("unknown-user", 1)
        assert not user_module.User.getAuthenticatedUser("alice", 2)
        assert not user_module.User.getAuthenticatedUser("alice", True)
        assert not user_module.User.getAuthenticatedUser(None, 1)
        assert user_module.User.checkPassword("alice", "a-test-only-password")
        assert not user_module.User.checkPassword("alice", "wrong-password")
    finally:
        sys.modules.pop("config", None)
        sys.modules.pop("app.models.user", None)


@pytest.fixture
def backend(tmp_path, monkeypatch):
    (tmp_path / "i18n").symlink_to(ROOT / "i18n", target_is_directory=True)
    monkeypatch.chdir(tmp_path)
    write_config(tmp_path, secret="isolated-test-secret")
    load_module("config", ROOT / "backend" / "config.py")
    from app.extensions import db
    from app.flask_ext import limiter_ip
    from app.controllers.user import bp as user_bp
    from app.pkgs.tools import storage
    from config import APP_SECRET_KEY
    import run as module

    application = Flask(__name__)
    application.secret_key = APP_SECRET_KEY
    application.config.update(TESTING=True, SQLALCHEMY_DATABASE_URI="sqlite://")
    application.before_request(module.require_login)
    application.register_blueprint(user_bp)
    limiter_ip.init_app(application)
    db.init_app(application)
    monkeypatch.setattr(module, "app", application)
    return module


def test_before_request_rejects_old_cookie_and_accepts_real_login(backend, monkeypatch):
    monkeypatch.setattr(backend, "AUTO_LOGIN", False)

    @backend.app.route("/test/protected")
    def protected():
        return {"success": True}

    with backend.app.test_client() as client:
        assert client.get("/test/protected").get_json()["code"] == 401

        forged = signed_cookie(OLD_PUBLIC_KEY, {"username": "demo_user", "user_id": 1})
        client.set_cookie("session", forged)
        assert client.get("/test/protected").get_json()["code"] == 401

        wrong = client.post("/user/login", json={
            "username": "demo_user", "password": "wrong-password",
        })
        assert wrong.get_json()["success"] is False
        with client.session_transaction() as session:
            assert not session.get("username")
            assert not session.get("user_id")

        client.set_cookie("session", signed_cookie(
            backend.app.secret_key, {"username": "not-a-user", "user_id": 1}
        ))
        assert client.get("/test/protected").get_json()["code"] == 401

        success = client.post("/user/login", json={
            "username": "demo_user", "password": "a-test-only-password",
        })
        assert success.get_json()["success"] is True
        assert client.get("/test/protected").get_json()["success"] is True


def test_local_auto_login_remains_available(backend, monkeypatch):
    from app.pkgs.tools import storage

    monkeypatch.setattr(backend, "AUTO_LOGIN", True)

    @backend.app.route("/test/auto-login")
    def auto_login():
        return {"username": storage.get("username")}

    with backend.app.test_client() as client:
        assert client.get("/test/auto-login").get_json()["username"] == "demo_user"
