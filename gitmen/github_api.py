import json
import os

import requests

CONFIG_GITHUB = os.path.expanduser("~/.gitmen_github.json")
API_URL = "https://api.github.com"
TIMEOUT = 15


class GitHubError(Exception):
    def __init__(self, status_code, message=""):
        super().__init__(message or f"HTTP {status_code}")
        self.status_code = status_code


def load_credentials():
    """Devolve (username, token). GITHUB_TOKEN/GH_TOKEN têm prioridade sobre o arquivo salvo."""
    username, token = None, None
    if os.path.exists(CONFIG_GITHUB):
        try:
            with open(CONFIG_GITHUB, "r") as f:
                config = json.load(f)
            username, token = config.get("username"), config.get("token")
        except (OSError, ValueError):
            pass
    env_token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    return username, env_token or token


def save_credentials(username, token):
    # Cria o arquivo já com permissão 600: o token não fica legível por outros usuários
    fd = os.open(CONFIG_GITHUB, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump({"username": username, "token": token}, f)
    try:
        os.chmod(CONFIG_GITHUB, 0o600)  # arquivos antigos criados como 644
    except OSError:
        pass


def _headers(token):
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def get_paginated(path, token=None, params=None):
    """Busca todas as páginas de um endpoint da API do GitHub."""
    results = []
    page = 1
    while True:
        query = {"per_page": 100, "page": page, **(params or {})}
        try:
            response = requests.get(
                f"{API_URL}{path}", headers=_headers(token), params=query, timeout=TIMEOUT
            )
        except requests.RequestException as e:
            raise GitHubError(0, str(e)) from e

        if response.status_code != 200:
            message = ""
            try:
                message = response.json().get("message", "")
            except ValueError:
                pass
            raise GitHubError(response.status_code, message)

        data = response.json()
        if not data:
            break
        results.extend(data)
        if len(data) < 100:
            break
        page += 1
    return results


def get_authenticated_login(token):
    try:
        response = requests.get(f"{API_URL}/user", headers=_headers(token), timeout=TIMEOUT)
    except requests.RequestException:
        return None
    if response.status_code == 200:
        return response.json().get("login")
    return None


def list_user_repos(username, token=None):
    """
    Lista repositórios do usuário. Se o token pertencer ao próprio usuário,
    inclui também os privados.
    """
    if token and (get_authenticated_login(token) or "").lower() == username.lower():
        return get_paginated("/user/repos", token, params={"affiliation": "owner"})
    return get_paginated(f"/users/{username}/repos", token)
