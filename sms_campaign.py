from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from typing import Any, Iterable


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(code)
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    """Small REST client: decode the response envelope before status handling."""

    def __init__(self, key: str | None = None, base_url: str = "https://api.infrai.cc"):
        self.key = key or os.environ.get("INFRAI_API_KEY", "")
        self.base_url = base_url.rstrip("/")

    def request(
        self,
        method: str,
        path: str,
        body: dict[str, Any],
        request_id: str,
    ) -> dict[str, Any]:
        payload = json.dumps(body).encode("utf-8")
        for attempt in range(4):
            request = urllib.request.Request(
                self.base_url + path,
                data=payload,
                method=method,
                headers={
                    "Authorization": f"Bearer {self.key}",
                    "Content-Type": "application/json",
                    "Idempotency-Key": request_id,
                },
            )
            try:
                with urllib.request.urlopen(request, timeout=20) as response:
                    status, raw, headers = response.status, response.read(), response.headers
            except urllib.error.HTTPError as error:
                status, raw, headers = error.code, error.read(), error.headers
            except urllib.error.URLError as error:
                raise InfraiError("TRANSPORT_ERROR", str(error.reason), 503) from error

            envelope = json.loads(raw.decode("utf-8") or "{}")
            if status == 429 and attempt < 3:
                retry_after = headers.get("Retry-After")
                delay = float(retry_after) if retry_after else 2**attempt
                time.sleep(delay)
                continue
            if not envelope.get("ok"):
                error = envelope.get("error") or {"code": "REQUEST_REJECTED"}
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            return envelope
        raise InfraiError("RETRY_LIMIT", {"path": path}, 429)

    def sms_batch_send(self, messages: list[dict[str, str]], request_id: str) -> dict[str, Any]:
        return self.request("POST", "/v1/sms/batch/send", {"messages": messages}, request_id)

    def queue_publish_batch(self, queue: str, messages: list[dict[str, Any]], request_id: str) -> dict[str, Any]:
        return self.request("POST", "/v1/queue/publish_batch", {"queue": queue, "messages": messages}, request_id)


@dataclass(frozen=True)
class PlayerAsset:
    asset_id: str
    player_id: str
    title: str
    moderation_status: str


@dataclass(frozen=True)
class LiveEvent:
    event_id: str
    title: str
    status: str


@dataclass(frozen=True)
class ModerationItem:
    asset_id: str
    reason: str


@dataclass(frozen=True)
class CampaignRecipient:
    player_id: str
    phone: str
    display_name: str


def eligible_recipients(
    recipients: Iterable[CampaignRecipient],
    assets: Iterable[PlayerAsset],
    event: LiveEvent,
    moderation_queue: Iterable[ModerationItem],
) -> list[CampaignRecipient]:
    """Only message players for a live event when their submitted asset is approved."""
    approved_players = {asset.player_id for asset in assets if asset.moderation_status == "approved"}
    blocked_assets = {item.asset_id for item in moderation_queue}
    approved_players -= {asset.player_id for asset in assets if asset.asset_id in blocked_assets}
    if event.status != "live":
        return []
    return [recipient for recipient in recipients if recipient.player_id in approved_players]


def build_campaign_messages(
    recipients: Iterable[CampaignRecipient], event: LiveEvent
) -> list[dict[str, str]]:
    return [{"to": recipient.phone, "body": f"{event.title} is live, {recipient.display_name}!"} for recipient in recipients]


def send_campaign(
    client: InfraiClient,
    queue: str,
    recipients: list[CampaignRecipient],
    assets: list[PlayerAsset],
    event: LiveEvent,
    moderation_queue: list[ModerationItem],
    campaign_id: str,
) -> dict[str, Any]:
    eligible = eligible_recipients(recipients, assets, event, moderation_queue)
    messages = build_campaign_messages(eligible, event)
    client.queue_publish_batch(queue, [{"campaign_id": campaign_id, "message": message} for message in messages], campaign_id + ":pace")
    delivery = client.sms_batch_send(messages, campaign_id + ":sms")
    return {"campaign_id": campaign_id, "eligible": len(eligible), "message_ids": delivery.get("data", {}).get("message_id", [])}
