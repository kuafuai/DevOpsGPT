import json
import os
from pathlib import Path
import re
import secrets
import sys
import yaml


LEGACY_APP_SECRET_KEY = "Es" + "*lsnGptDevOps"


def get_config_path():
    return Path(os.environ.get("DEVOPSGPT_CONFIG", "env.yaml"))


def load_config_file():
    with get_config_path().open("r", encoding="utf-8") as file:
        source = file.read()
    document = yaml.compose(source)
    if document and hasattr(document, "value"):
        keys = [key.value for key, _ in document.value]
        if len(keys) != len(set(keys)):
            raise ValueError("Duplicate keys are not allowed in env.yaml.")
    return yaml.safe_load(source)


def persist_generated_secret(env_path, secret):
    """Replace the empty template value so YAML and legacy readers see the same key."""
    with env_path.open("r", encoding="utf-8") as file:
        source = file.read()
    replacement = f"APP_SECRET_KEY: {json.dumps(secret)}"
    source, replacements = re.subn(
        r"(?m)^APP_SECRET_KEY[ \t]*:.*$", replacement, source, count=1
    )
    if replacements == 0:
        source = source.rstrip("\n") + "\n\n" + replacement + "\n"
    temporary_path = env_path.with_name(env_path.name + ".secret-tmp")
    with temporary_path.open("w", encoding="utf-8") as file:
        file.write(source)
    temporary_path.replace(env_path)
    try:
        env_path.chmod(0o600)
    except OSError:
        pass


def read_config(key):
    config = load_config_file()
    if key not in config:
        if key == "APP_SECRET_KEY":
            return ""
        print(f"\033[91mError: Missing required configuration: {key}. 配置项缺失：{key}。\033[0m", file=sys.stderr)
        raise SystemExit(1)
    return config[key]


REQUIREMENT_STATUS_NotStarted = "NotStarted"
REQUIREMENT_STATUS_InProgress = "InProgress"
REQUIREMENT_STATUS_Completed = "Completed"
REQUIREMENT_STATUS_Evaluated = "Evaluated"
REQUIREMENT_STATUS_Canceled = "Canceled"

REQUIREMENT_MEM_STEP_Requirement_clarify = "Requirement_clarify"
REQUIREMENT_MEM_STEP_Requirement_organize = "Requirement_organize"
REQUIREMENT_MEM_STEP_Requirement_adjust = "Requirement_adjust"
REQUIREMENT_MEM_STEP_Requirement_review = "Requirement_review"
REQUIREMENT_MEM_STEP_API_subtasks = "API_subtasks"
REQUIREMENT_MEM_STEP_API_organize = "API_organize"
REQUIREMENT_MEM_STEP_Subtask_chooseLib = "Subtask_chooseLib"
REQUIREMENT_MEM_STEP_Subtask_Subtask_genStruct = "Subtask_genStruct"
REQUIREMENT_MEM_STEP_Subtask_subtasks = "Subtask_subtasks"
REQUIREMENT_MEM_STEP_Subtask_pseudocode = "Subtask_pseudocode"
REQUIREMENT_MEM_STEP_Subtask_code = "Subtask_code"
REQUIREMENT_MEM_STEP_Code_checkCode = "Code_checkCode"
REQUIREMENT_MEM_STEP_Code_referenceRepair = "Code_referenceRepair"
REQUIREMENT_MEM_STEP_Code_analyzeError = "Code_analyzeError"
REQUIREMENT_MEM_STEP_Code_fixError = "Code_fixError"
REQUIREMENT_MEM_STEP_Code_reviewCode = "Code_reviewCode"
REQUIREMENT_MEM_STEP_Code_mergeCode = "Code_mergeCode"
REQUIREMENT_MEM_STEP_Code_genCode = "Code_genCode"
REQUIREMENT_MEM_STEP_DevOps_compileCheck = "DevOps_compileCheck"
REQUIREMENT_MEM_STEP_DevOps_lintCheck = "DevOps_lintCheck"
REQUIREMENT_MEM_STEP_DevOps_unitTest = "DevOps_unitTest"
REQUIREMENT_MEM_STEP_DevOps_apiTest = "DevOps_apiTest"
REQUIREMENT_MEM_STEP_DevOps_CI = "DevOps_CI"
REQUIREMENT_MEM_STEP_DevOps_CD = "DevOps_CD"

REQUIREMENT_MEM_TYPE_RequirementDocument = "RequirementDocument"
REQUIREMENT_MEM_TYPE_APIDocument = "APIDocument"
REQUIREMENT_MEM_TYPE_Subtask = "Subtask"
REQUIREMENT_MEM_TYPE_Code = "Code"
REQUIREMENT_MEM_TYPE_DevOps = "DevOps"

try:
    SITE_NAME = read_config("SITE_NAME")
    INVITATION_CODE = read_config("INVITATION_CODE")
    BACKEND_HOST = read_config("BACKEND_HOST")
    BACKEND_URL = read_config("BACKEND_URL")
    BACKEND_DEBUG = read_config("BACKEND_DEBUG")
    LANGUAGE = read_config("LANGUAGE")
    BACKEND_PORT = read_config("BACKEND_PORT")
    APP_SECRET_KEY = read_config("APP_SECRET_KEY")
    if APP_SECRET_KEY == LEGACY_APP_SECRET_KEY:
        raise ValueError(
            "The previous default APP_SECRET_KEY is publicly known and must not be used. "
            "Remove APP_SECRET_KEY from env.yaml or set it to '' to generate a new secret, "
            "then restart DevOpsGPT. Existing login sessions will be invalidated."
        )
    if not APP_SECRET_KEY:
        env_path = get_config_path()
        APP_SECRET_KEY = secrets.token_urlsafe(48)
        persist_generated_secret(env_path, APP_SECRET_KEY)
    WORKSPACE_PATH = read_config("WORKSPACE_PATH")
    AICODER_ALLOWED_ORIGIN = json.loads(read_config("AICODER_ALLOWED_ORIGIN"))
    SQLALCHEMY_DATABASE_URI = read_config("SQLALCHEMY_DATABASE_URI")
    GPT_KEYS = json.loads(read_config("GPT_KEYS"))
    LLM_MODEL = read_config("LLM_MODEL")
    GPT_KEYS_BACKUP =  json.loads(read_config("GPT_KEYS_BACKUP"))
    MODE = read_config("MODE")
    GRADE = read_config("GRADE")
    AUTO_LOGIN = read_config("AUTO_LOGIN")
    USERS = json.loads(read_config("USERS"))
    if not isinstance(USERS, dict) or not all(
        isinstance(username, str) and username and isinstance(password, str) and password
        for username, password in USERS.items()
    ):
        raise ValueError("USERS must contain non-empty username and password strings.")
    if AUTO_LOGIN:
        addresses = ("127.0.0.1", "localhost", "::1")
        if BACKEND_HOST not in addresses:
            raise ValueError(
                "AUTO_LOGIN is only allowed when BACKEND_HOST is 127.0.0.1, localhost or ::1. "
                "Disable AUTO_LOGIN before exposing the backend on a network."
            )
        if "demo_user" not in USERS:
            raise ValueError("AUTO_LOGIN requires a demo_user entry in USERS.")
    DEVOPS_TOOLS = read_config("DEVOPS_TOOLS")
    GIT_ENABLED = read_config("GIT_ENABLED")
    GIT_URL = read_config("GIT_URL")
    GIT_API = read_config("GIT_API")
    GIT_TOKEN = read_config("GIT_TOKEN")
    GIT_USERNAME = read_config("GIT_USERNAME")
    GIT_EMAIL = read_config("GIT_EMAIL")
    GITHUB_PROXY = read_config("GITHUB_PROXY")
    CD_TOOLS = read_config("CD_TOOLS")
    CD_ACCESS_KEY = read_config("CD_ACCESS_KEY")
    CD_SECRET_KEY = read_config("CD_SECRET_KEY")
    EMAIL_SERVER = read_config("EMAIL_SERVER")
    EMAIL_PORT = read_config("EMAIL_PORT")
    EMAIL_SSL = read_config("EMAIL_SSL")
    EMAIL_SENDER = read_config("EMAIL_SENDER")
    EMAIL_PASSWORD = read_config("EMAIL_PASSWORD")

    PAYPAL_MODE = read_config("PAYPAL_MODE")
    PAYPAL_ID = read_config("PAYPAL_ID")
    PAYPAL_SECRET = read_config("PAYPAL_SECRET")

    ALIPAY_SERVER = read_config("ALIPAY_SERVER")
    ALIPAY_ID = read_config("ALIPAY_ID")
    ALIPAY_PRIVATE_KEY = read_config("ALIPAY_PRIVATE_KEY")
    ALIPAY_PUBLIC_KEY = read_config("ALIPAY_PUBLIC_KEY")
except SystemExit:
    raise
except Exception as e:
    print(f"\033[91mError: Invalid configuration: {str(e)}. 配置错误：{str(e)}。\033[0m", file=sys.stderr)
    raise SystemExit(1)