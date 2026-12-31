import pytest

from discord import (
    ContentScanningMetadataFlags,
    Embed,
    EmbedFlags,
    EmbedMedia,
    EmbedMediaFlags,
    UnfurledMediaItem,
    UnfurledMediaItemFlags,
)

URL = "https://example.com/image.png"


@pytest.mark.parametrize("kind", ["image", "thumbnail"])
def test_embed_media_alt_text(kind):
    embed = Embed()
    set_media = getattr(embed, f"set_{kind}")

    set_media(url=URL)
    assert embed.to_dict()[kind] == {"url": URL}

    set_media(url=URL, description="A cat")
    assert embed.to_dict()[kind] == {"url": URL, "description": "A cat"}

    set_media(url=URL, description=None)
    assert embed.to_dict()[kind] == {"url": URL}

    setattr(embed, kind, EmbedMedia(URL))
    assert embed.to_dict()[kind] == {"url": URL}


def test_embed_media_zero_is_not_missing():
    media = EmbedMedia.from_dict({"url": URL, "flags": 0, "placeholder_version": 0})
    assert media.flags == EmbedMediaFlags()
    assert media.placeholder_version == 0

    media = EmbedMedia.from_dict({"url": URL})
    assert media.flags is None
    assert media.placeholder_version is None


@pytest.mark.parametrize(
    ("flag_type", "name", "bit"),
    [
        (UnfurledMediaItemFlags, "is_animated", 1 << 0),
        (ContentScanningMetadataFlags, "contains_explicit_content", 1 << 0),
        (EmbedFlags, "is_content_inventory_entry", 1 << 5),
        (EmbedMediaFlags, "is_animated", 1 << 5),
    ],
)
def test_media_flag_construction(flag_type, name, bit):
    assert flag_type().value == 0
    flags = flag_type(**{name: True})
    assert flags.value == bit
    assert getattr(flags, name) is True


def test_unfurled_media_uses_media_flags():
    item = UnfurledMediaItem(URL)
    assert item.flags == UnfurledMediaItemFlags()

    item = UnfurledMediaItem.from_dict(
        {"url": URL, "flags": 1, "attachment_id": "123456789012345678"}
    )
    assert item.flags.is_animated
    assert item.attachment_id == 123456789012345678
    assert item.to_dict() == {"url": URL}

    item = UnfurledMediaItem.from_dict({"url": URL})
    assert not item.flags.is_animated
    assert item.attachment_id is None
