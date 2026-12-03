"""Thin adapter over ArcGIS Enterprise REST. Reads only. The mock serves the sample inventory offline.

The live adapter sends GET requests only, reads its URL and token from the environment, and passes the token in a
header so it never appears in a URL, an audit entry or an error message. Endpoint paths are from the public REST
layout and have NOT been checked against a live server."""
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

from .gateway import ToolFailure

SAMPLE = Path(__file__).with_name("sample_inventory.json")


class MockAdapter:
    name = "mock"

    def __init__(self, path=SAMPLE):
        self.data = json.loads(Path(path).read_text(encoding="utf-8"))

    def inventory(self):
        return self.data["inventory"]

    def services(self):
        return [dict(service) for service in self.data["services"]]

    def items(self):
        return [dict(item) for item in self.data["items"]]

    def apply(self, action, target):
        return {"status": "simulated", "action": action, "target": target,
                "note": "mock adapter: nothing was changed"}


class EnterpriseAdapter:
    name = "enterprise"

    def __init__(self, base_url=None, token=None, timeout=20):
        self.base = (base_url or os.environ.get("ENTERPRISE_GIS_URL", "")).rstrip("/")
        self.token = token if token is not None else os.environ.get("ENTERPRISE_GIS_TOKEN", "")
        self.timeout = timeout
        if not self.base:
            raise ValueError("ENTERPRISE_GIS_URL is not set")

    def _get(self, path, **params):
        query = urllib.parse.urlencode({"f": "json", **params})
        request = urllib.request.Request(f"{self.base}{path}?{query}")
        if self.token:
            request.add_header("X-Esri-Authorization", f"Bearer {self.token}")
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
        except (OSError, ValueError) as err:
            raise ToolFailure(f"read failed: {type(err).__name__}") from None
        if not isinstance(data, dict) or "error" in data:
            raise ToolFailure("the site returned an error for this read")
        return data

    def inventory(self):
        portal = self._get("/sharing/rest/portals/self")
        machines = self._get("/arcgis/admin/machines").get("machines", [])
        return {
            "portal": {"name": portal.get("name", ""), "version": portal.get("currentVersion", ""),
                       "url": self.base},
            "machines": [{"name": m.get("machineName", ""), "roles": m.get("roles", [])} for m in machines],
            "data_stores": [{"type": d.get("type", ""), "name": d.get("path", ""), "state": "reported"}
                            for d in self._get("/arcgis/admin/data/items").get("items", [])],
            "web_adaptors": [], "federated": None, "users": {}, "groups": [],
        }

    def services(self):
        listing = self._get("/arcgis/admin/services")
        found = []
        for service in listing.get("services", []):
            found.append({"name": service.get("serviceName", ""), "folder": "", "type": service.get("type", ""),
                          "state": "", "instances": {}, "last_error": ""})
        return found

    def service_status(self, service):
        status = self._get(f"/arcgis/admin/services/{service['name']}.{service['type']}/status")
        service["state"] = status.get("realTimeState", "UNKNOWN")
        service["instances"] = {"started": status.get("instancesStarted", 0),
                                "total": status.get("instancesTotal", 0)}
        return service

    def items(self):
        found = self._get("/sharing/rest/search", q="*", num=100).get("results", [])
        return [{"id": i.get("id", ""), "title": i.get("title", ""), "type": i.get("type", ""),
                 "owner": i.get("owner", ""), "owner_active": True,
                 "access": i.get("access", ""), "groups": []} for i in found]

    def apply(self, action, target):
        raise ToolFailure("write calls are disabled in this build")
