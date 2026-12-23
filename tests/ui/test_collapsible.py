# pyright: basic
"""
The MIT License (MIT)

Copyright (c) 2021-present Pycord Development

Permission is hereby granted, free of charge, to any person obtaining a
copy of this software and associated documentation files (the "Software"),
to deal in the Software without restriction, including without limitation
the rights to use, copy, modify, merge, publish, distribute, sublicense,
and/or sell copies of the Software, and to permit persons to whom the
Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS
OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER
DEALINGS IN THE SOFTWARE.
"""

from __future__ import annotations

from typing import ClassVar

import pytest

import discord
from discord.types.components import CollapsibleComponent as CollapsibleComponentPayload
from discord.ui import (
    ActionRow,
    Button,
    Collapsible,
    CollapsibleItem,
    DesignerModal,
    DesignerView,
    Section,
    TextDisplay,
)


def make_text_displays(
    n: int = 0, start: int = 0
) -> list[TextDisplay[DesignerView, DesignerModal]]:
    return [TextDisplay(str(start + i)) for i in range(n)]


def make_item(
    n: int = 1,
    label: str | None = None,
    description: str | None = None,
    expanded: bool = False,
    start: int = 0,
) -> CollapsibleItem:
    return CollapsibleItem(
        *make_text_displays(n, start=start),
        label=label or str(n),
        description=description,
        expanded=expanded,
    )


class TestCollapsibleItem:
    def test_basic_construction(self):
        item = CollapsibleItem(
            *make_text_displays(3),
            label="Hello",
            description="World!",
            expanded=True,
        )
        assert item.label == "Hello"
        assert item.description == "World!"
        assert item.expanded is True
        assert len(item.components) == 3

    def test_default_collapsed(self):
        item = CollapsibleItem(label="Hello", description="World!")
        assert item.expanded is False

    def test_no_description(self):
        item = CollapsibleItem(label="Hello")
        assert item.description is None

    def test_to_dict(self):
        item = CollapsibleItem(
            *make_text_displays(3),
            label="Hello",
            description="World!",
            expanded=True,
        )
        payload = item.to_component_dict()
        assert payload["label"] == "Hello"
        assert (
            payload["description"]  # pyright: ignore[reportTypedDictNotRequiredAccess]
            == "World!"
        )
        assert len(payload["components"]) == 3


class TestCollapsible:
    def test_construction(self):
        collapsible = Collapsible(make_item(1), make_item(1, start=10))
        assert len(collapsible.items) == 2

    def test_type(self):
        assert Collapsible(make_item(1)).type == discord.ComponentType.collapsible

    def test_rejects_wrong_type(self):
        with pytest.raises(TypeError, match="CollapsibleItem"):
            Collapsible(make_text_displays(1))  # type: ignore  # pyright: ignore[reportArgumentType]

    def test_max_10_items(self):
        collapsible = Collapsible(*(make_item(1, start=i) for i in range(10)))
        with pytest.raises(ValueError, match="10"):
            collapsible.add_item(make_item(1, start=100))

    async def test_constructor_over_limit(self):
        with pytest.raises(ValueError, match="10"):
            Collapsible(*(make_item(1, start=i) for i in range(11)))

    async def test_add_and_remove_item(self):
        collapsible = Collapsible()
        item = make_item(1)
        collapsible.add_item(item)
        assert item in collapsible.items
        collapsible.remove_item(item)
        assert item not in collapsible.items

    def test_add_items(self):
        collapsible = Collapsible()
        items = make_text_displays(3)
        collapsible.add_items(*items, label="Hi", description="World!", expanded=True)
        assert len(collapsible.items) == 1
        assert len(collapsible.items[0].components) == 3
        assert collapsible.items[0].label == "Hi"
        assert collapsible.items[0].description == "World!"
        assert collapsible.items[0].expanded is True

    async def test_get_item_searches_all_groups(self):
        collapsible = Collapsible(
            CollapsibleItem(
                ActionRow(
                    Button(custom_id="item_1"),
                ),
                TextDisplay("Test"),
                label="Item 1",
            ),
            CollapsibleItem(
                TextDisplay("Test"),
                Section(
                    TextDisplay("Test"),
                    accessory=Button(custom_id="item_2"),
                ),
                label="Item 2",
            ),
        )
        assert collapsible.get_item("item_2") is not None
        assert collapsible.get_item("nope") is None

    async def test_disable_all_items(self):
        collapsible = Collapsible(
            CollapsibleItem(
                ActionRow(
                    Button(custom_id="item_1"),
                ),
                TextDisplay("Test"),
                label="Item 1",
            ),
            CollapsibleItem(
                TextDisplay("Test"),
                Section(
                    TextDisplay("Test"),
                    accessory=Button(custom_id="item_2"),
                ),
                label="Item 2",
            ),
        )
        assert not any(
            (hasattr(i, "disabled") and i.disabled) for i in collapsible.walk_items()
        )
        collapsible.disable_all_items()
        assert all(
            (hasattr(i, "disabled") and i.disabled) for i in collapsible.walk_items()
        )
        collapsible.enable_all_items()
        assert not any(
            (hasattr(i, "disabled") and i.disabled) for i in collapsible.walk_items()
        )

    def test_disable_all_items_with_exclusions(self):

        collapsible = Collapsible(
            CollapsibleItem(
                ActionRow(
                    Button(custom_id="item_1"),
                ),
                TextDisplay("Test"),
                label="Item 1",
            ),
            CollapsibleItem(
                TextDisplay("Test"),
                Section(
                    TextDisplay("Test"),
                    accessory=Button(custom_id="item_2"),
                ),
                label="Item 2",
            ),
        )
        item: Button = collapsible.get_item("item_1")  # type: ignore
        assert item is not None
        assert not any(
            (hasattr(i, "disabled") and i.disabled) for i in collapsible.walk_items()
        )

        collapsible.disable_all_items(exclusions=[item])
        assert all(
            ((not i.disabled) if i.custom_id == "item_1" else i.disabled)
            for i in collapsible.walk_items()
            if hasattr(i, "disabled") and hasattr(i, "custom_id")
        )
        assert not item.disabled

        item.disabled = True
        assert all(
            (hasattr(i, "disabled") and i.disabled) for i in collapsible.walk_items()
        )
        collapsible.enable_all_items(exclusions=[item])
        assert not any(
            ((not i.disabled) if i.custom_id == "item_1" else i.disabled)
            for i in collapsible.walk_items()
            if hasattr(i, "disabled") and hasattr(i, "custom_id")
        )

    async def test_to_dict(self):
        payload = Collapsible(
            make_item(2, label="A"), make_item(1, start=5)
        ).to_component_dict()
        assert payload["type"] == discord.ComponentType.collapsible.value
        assert len(payload["items"]) == 2
        assert (
            payload["items"][0][
                "label"
            ]  # pyright: ignore[reportTypedDictNotRequiredAccess]
            == "A"
        )

    async def test_subclass_pattern(self):
        class BasicCollapsible(Collapsible):
            def __init__(self, index: int):
                super().__init__(make_item(2, start=index * 10))

        assert len(BasicCollapsible(1).items) == 1


class TestDesignerViewIntegration:
    async def test_inside_container(self):
        view = DesignerView(timeout=None)
        view.add_item(
            discord.ui.Container(
                Collapsible(
                    CollapsibleItem(
                        Section(
                            *make_text_displays(3),
                            accessory=Button(custom_id="press_me"),
                        ),
                        label="Open Me!",
                    )
                )
            )
        )
        assert view.is_components_v2()
        assert view.is_dispatchable()
        assert view.is_persistent()

    async def test_get_item_finds_nested_button(self):
        view = DesignerView(timeout=None)
        view.add_item(
            discord.ui.Container(
                Collapsible(
                    CollapsibleItem(
                        Section(
                            *make_text_displays(3),
                            accessory=Button(custom_id="press_me"),
                        ),
                        label="Open Me!",
                    )
                )
            )
        )
        assert view.get_item("press_me") is not None

    async def test_remove_item_by_custom_id(self):
        view = DesignerView(timeout=None)
        view.add_item(
            discord.ui.Container(
                Collapsible(
                    CollapsibleItem(
                        ActionRow(
                            Button(custom_id="item_0"), Button(custom_id="item_1")
                        ),
                        label="Collapsible Label",
                    )
                )
            )
        )
        view.remove_item("item_0")
        assert view.get_item("item_0") is None
        assert view.get_item("item_1") is not None

    async def test_to_components(self):
        view = DesignerView(timeout=None)
        view.add_item(
            discord.ui.Container(
                Collapsible(
                    CollapsibleItem(
                        ActionRow(
                            Button(custom_id="item_0"), Button(custom_id="item_1")
                        ),
                        label="L",
                    )
                )
            )
        )
        payload = view.to_components()
        assert len(payload) == 1
        collapsible = payload[0]["components"][0]
        assert collapsible["type"] == discord.ComponentType.collapsible.value
        assert collapsible["items"][0]["label"] == "L"


class TestComponentModels:
    PAYLOAD: ClassVar[CollapsibleComponentPayload] = {
        "type": discord.ComponentType.collapsible.value,
        "id": 3,
        "items": [
            {
                "label": "Item 1",
                "description": "Description 1",
                "expanded": True,
                "components": [
                    {
                        "id": 4,
                        "type": discord.ComponentType.text_display.value,
                        "content": "Hello World!",
                    }
                ],
            },
            {
                "label": "Item 2",
                "description": "Description 2",
                "expanded": False,
                "components": [
                    {
                        "id": 5,
                        "type": discord.ComponentType.text_display.value,
                        "content": "Hello World!",
                    }
                ],
            },
        ],
    }

    async def test_component_from_payload(self):
        from discord.components import Collapsible as CollapsibleComponent

        component = CollapsibleComponent(self.PAYLOAD)
        assert component.type == discord.ComponentType.collapsible
        assert component.id == 3
        assert len(component.items) == 2
        assert component.items[0].label == "Item 1"
        assert len(component.items[0].components) == 1

    async def test_component_to_dict_roundtrip(self):
        from discord.components import Collapsible as CollapsibleComponent

        out = CollapsibleComponent(self.PAYLOAD).to_dict()
        assert out == self.PAYLOAD
