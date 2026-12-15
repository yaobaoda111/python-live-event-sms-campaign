import json
import os

from sms_campaign import (
    CampaignRecipient,
    InfraiClient,
    LiveEvent,
    ModerationItem,
    PlayerAsset,
    send_campaign,
)


def main() -> None:
    if not os.environ.get("INFRAI_API_KEY"):
        raise SystemExit("Set INFRAI_API_KEY before running the campaign")
    recipient_phone = os.environ.get("CAMPAIGN_RECIPIENT_PHONE")
    if not recipient_phone:
        raise SystemExit("Set CAMPAIGN_RECIPIENT_PHONE before running the campaign")
    result = send_campaign(
        InfraiClient(),
        queue="launch-night-sms",
        recipients=[CampaignRecipient("p-7", recipient_phone, "Mina")],
        assets=[PlayerAsset("asset-7", "p-7", "Crystal Bow", "approved")],
        event=LiveEvent("launch-night", "Launch Night", "live"),
        moderation_queue=[],
        campaign_id="launch-night-2026-01",
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
