import os
from aternos import Client, AternosServer


class AternosError(Exception):
    pass


class AternosClient:
    def __init__(self, username: str, password: str, server_name: str | None = None):
        self._username = username
        self._password = password
        self._server_name = server_name
        self._client = self._login()

    def _login(self) -> Client:
        try:
            return Client.from_credentials(self._username, self._password)
        except Exception as e:
            raise AternosError(f"Login failed: {e}") from e

    def _reconnect(self):
        self._client = self._login()

    def _get_server(self) -> AternosServer:
        try:
            servers = self._client.list_servers()
        except Exception as e:
            raise AternosError(f"Failed to fetch servers: {e}") from e

        if not servers:
            raise AternosError("No servers found on your Aternos account.")

        if self._server_name:
            matches = [s for s in servers if self._server_name.lower() in s.address.lower()]
            if not matches:
                raise AternosError(
                    f'No server matching "{self._server_name}" found. '
                    f'Check ATERNOS_SERVER in .env.'
                )
            return matches[0]

        if len(servers) == 1:
            return servers[0]

        names = ", ".join(s.address for s in servers)
        raise AternosError(
            f"Multiple servers found: {names}\n"
            "Set ATERNOS_SERVER=<name> in your .env file."
        )

    def _run(self, func, *args, **kwargs):
        try:
            return func(*args, **kwargs)
        except AternosError:
            raise
        except Exception as e:
            if "401" in str(e) or "auth" in str(e).lower() or "login" in str(e).lower():
                self._reconnect()
                try:
                    return func(*args, **kwargs)
                except Exception as e2:
                    raise AternosError(str(e2)) from e2
            raise AternosError(str(e)) from e

    def list_servers(self) -> list[dict]:
        def _do():
            servers = self._client.list_servers()
            return [
                {"name": s.address, "status": s.status}
                for s in servers
            ]
        return self._run(_do)

    def get_status(self) -> dict:
        def _do():
            s = self._get_server()
            players = getattr(s, "players_list", None) or []
            return {
                "status": s.status,
                "address": s.address,
                "players": list(players),
                "player_count": len(players),
            }
        return self._run(_do)

    def start_server(self) -> None:
        def _do():
            self._get_server().start()
        self._run(_do)

    def stop_server(self) -> None:
        def _do():
            self._get_server().stop()
        self._run(_do)

    def get_players(self) -> list[str]:
        def _do():
            s = self._get_server()
            players = getattr(s, "players_list", None) or []
            return list(players)
        return self._run(_do)

    def send_command(self, cmd: str) -> None:
        def _do():
            s = self._get_server()
            if s.status != "online":
                raise AternosError("Server must be online to run console commands.")
            s.send_command(cmd)
        self._run(_do)
