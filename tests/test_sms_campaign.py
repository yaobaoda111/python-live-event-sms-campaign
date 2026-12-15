from sms_campaign import CampaignRecipient, LiveEvent, ModerationItem, PlayerAsset, eligible_recipients


def test_moderation_queue_keeps_submitted_asset_out_of_live_campaign():
    recipients = [
        CampaignRecipient("approved-player", "+15550000001", "Ari"),
        CampaignRecipient("queued-player", "+15550000002", "Bo"),
    ]
    assets = [
        PlayerAsset("asset-ok", "approved-player", "Sword", "approved"),
        PlayerAsset("asset-review", "queued-player", "Shield", "approved"),
    ]
    selected = eligible_recipients(
        recipients,
        assets,
        LiveEvent("event-1", "Launch Night", "live"),
        [ModerationItem("asset-review", "player report")],
    )
    assert [recipient.player_id for recipient in selected] == ["approved-player"]
