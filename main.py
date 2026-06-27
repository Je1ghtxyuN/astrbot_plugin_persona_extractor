"""AstrBot Persona Extractor Plugin - extracts user personas from group chat history."""

import logging
import time
from pathlib import Path

from astrbot.api.event import AstrMessageEvent
from astrbot.api.event.filter import (
    EventMessageType,
    PermissionType,
    command,
    command_group,
    event_message_type,
    permission_type,
)
from astrbot.api.star import Star, StarTools

from .analyzer import analyze_style
from .extractor import (
    extract_conversation_pairs,
    extract_standalone_messages,
    get_sender_name,
    get_total_messages,
)
from .generator import build_system_prompt
from .storage import MessageStorage

logger = logging.getLogger(__name__)

SELF_LEARNING_DB = "/AstrBot/data/self_learning_data/messages.db"


class PersonaExtractor(Star):
    def __init__(self, context, config: dict = None):
        super().__init__(context, config)
        self.config = config or {}
        self.data_dir = StarTools.get_data_dir()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.storage = MessageStorage(self.data_dir / "persona_extractor.db")
        self._self_learning_db = None

    @property
    def self_learning_db(self) -> str | None:
        if self._self_learning_db is None:
            if self.config.get("read_self_learning_db", False):
                path = Path(SELF_LEARNING_DB)
                if path.exists():
                    self._self_learning_db = str(path)
                else:
                    self._self_learning_db = ""
            else:
                self._self_learning_db = ""
        return self._self_learning_db or None

    # -- Message Collection Hook --

    @event_message_type(EventMessageType.GROUP_MESSAGE)
    async def collect_message(self, event: AstrMessageEvent):
        if not self.config.get("enable_collection", True):
            return
        message_text = event.get_message_str()
        if not message_text or len(message_text) < 2:
            return
        sender_id = event.get_sender_id()
        sender_name = event.get_sender_name()
        group_id = event.get_group_id()
        if not group_id or not sender_id:
            return
        ts = int(time.time())
        try:
            ts = int(event.message_obj.timestamp)
        except (AttributeError, ValueError):
            pass
        self.storage.insert_message(group_id, sender_id, sender_name, message_text, ts)

    # -- Commands --

    @command_group("persona_gen")
    def persona_gen_group(self):
        pass

    @persona_gen_group.command("run", alias={"生成"})
    @permission_type(PermissionType.ADMIN)
    async def gen_run(self, event: AstrMessageEvent, qq_id: str, name: str, aliases: str = ""):
        """Generate persona from chat history.

        Args:
            qq_id(string): Target user QQ number
            name(string): Persona name
            aliases(string): Alias description (optional, e.g. "also called Piggy")
        """
        yield event.plain_result(f"Starting extraction for {name} (QQ: {qq_id})...")

        plugin_db = str(self.data_dir / "persona_extractor.db")
        sl_db = self.self_learning_db

        total = get_total_messages(plugin_db, qq_id, sl_db)
        if total == 0:
            yield event.plain_result(f"No messages found for {qq_id}. Check that collection is enabled or the user has sent messages.")
            return

        yield event.plain_result(f"Found {total} messages, extracting conversation patterns...")

        pairs = extract_conversation_pairs(
            plugin_db, qq_id,
            days=self.config.get("extraction_days", 30),
            max_pairs=self.config.get("max_pairs", 60),
            time_window=self.config.get("pair_time_window", 120),
            self_learning_db_path=sl_db,
        )
        standalone = extract_standalone_messages(
            plugin_db, qq_id,
            days=self.config.get("extraction_days", 30),
            max_standalone=self.config.get("max_standalone", 40),
            min_length=self.config.get("min_msg_length", 3),
            max_length=self.config.get("max_msg_length", 100),
            self_learning_db_path=sl_db,
        )

        if not pairs and not standalone:
            yield event.plain_result("Extraction returned empty results. User may not have enough conversation data.")
            return

        yield event.plain_result(f"Extracted: {len(pairs)} conversation pairs, {len(standalone)} standalone messages. Analyzing style...")

        style = await analyze_style(self.context, name, pairs, standalone)
        if style:
            yield event.plain_result("Style analysis complete, generating persona config...")
        else:
            yield event.plain_result("Style analysis failed or skipped, generating persona from raw data only...")

        system_prompt = build_system_prompt(
            persona_name=name,
            sender_id=qq_id,
            pairs=pairs,
            standalone=standalone,
            style_analysis=style,
            aliases=aliases,
            extra_instructions=self.config.get("extra_instructions", ""),
        )

        try:
            existing = self.context.persona_manager.get_persona_v3_by_id(name)
            if existing:
                await self.context.persona_manager.update_persona(
                    persona_id=name,
                    system_prompt=system_prompt,
                )
                yield event.plain_result(f"Updated persona '{name}' ({len(system_prompt)} chars). Use /persona {name} to switch.")
            else:
                await self.context.persona_manager.create_persona(
                    persona_id=name,
                    system_prompt=system_prompt,
                )
                yield event.plain_result(f"Created persona '{name}' ({len(system_prompt)} chars). Use /persona {name} to switch.")
        except Exception as e:
            logger.error(f"Failed to save persona: {e}")
            yield event.plain_result(f"Failed to save persona: {e}")

    @persona_gen_group.command("preview", alias={"预览"})
    @permission_type(PermissionType.ADMIN)
    async def gen_preview(self, event: AstrMessageEvent, qq_id: str):
        """Preview extraction results without generating persona.

        Args:
            qq_id(string): Target user QQ number
        """
        plugin_db = str(self.data_dir / "persona_extractor.db")
        sl_db = self.self_learning_db

        total = get_total_messages(plugin_db, qq_id, sl_db)
        if total == 0:
            yield event.plain_result(f"No messages found for {qq_id}.")
            return

        sender_name = get_sender_name(plugin_db, qq_id, sl_db)
        pairs = extract_conversation_pairs(
            plugin_db, qq_id,
            days=self.config.get("extraction_days", 30),
            max_pairs=self.config.get("max_pairs", 60),
            time_window=self.config.get("pair_time_window", 120),
            self_learning_db_path=sl_db,
        )
        standalone = extract_standalone_messages(
            plugin_db, qq_id,
            days=self.config.get("extraction_days", 30),
            max_standalone=self.config.get("max_standalone", 40),
            min_length=self.config.get("min_msg_length", 3),
            max_length=self.config.get("max_msg_length", 100),
            self_learning_db_path=sl_db,
        )

        lines = [
            f"=== Preview: {sender_name} (QQ: {qq_id}) ===",
            f"Total messages: {total}",
            f"Conversation pairs: {len(pairs)}",
            f"Standalone messages: {len(standalone)}",
        ]
        if pairs:
            lines.append("\n--- Example pairs ---")
            for p in pairs[:5]:
                lines.append(f"Other: {p['other_msg'][:60]}")
                lines.append(f"{sender_name}: {p['reply'][:60]}")
                lines.append("")
        if standalone:
            lines.append("--- Example standalone ---")
            for msg in standalone[:5]:
                lines.append(f"{sender_name}: {msg}")

        yield event.plain_result("\n".join(lines))

    @persona_gen_group.command("list", alias={"列表"})
    async def gen_list(self, event: AstrMessageEvent):
        """List all personas."""
        personas = await self.context.persona_manager.get_all_personas()
        if not personas:
            yield event.plain_result("No personas found.")
            return

        lines = ["=== Personas ==="]
        for p in personas:
            lines.append(f"- {p.persona_id} ({len(p.system_prompt)} chars)")
        yield event.plain_result("\n".join(lines))

    @persona_gen_group.command("update", alias={"更新"})
    @permission_type(PermissionType.ADMIN)
    async def gen_update(self, event: AstrMessageEvent, name: str):
        """Re-generate an existing persona with latest data.

        Args:
            name(string): Persona name to update
        """
        existing = self.context.persona_manager.get_persona_v3_by_id(name)
        if not existing:
            yield event.plain_result(f"Persona '{name}' does not exist.")
            return

        import re
        match = re.search(r'QQ[：:]\s*(\d+)', existing.get('prompt', ''))
        if not match:
            yield event.plain_result(f"Cannot extract QQ number from persona. Use /persona_gen run to regenerate.")
            return

        qq_id = match.group(1)
        async for result in self.gen_run(event, qq_id, name):
            yield result

    @persona_gen_group.command("delete", alias={"删除"})
    @permission_type(PermissionType.ADMIN)
    async def gen_delete(self, event: AstrMessageEvent, name: str):
        """Delete a persona.

        Args:
            name(string): Persona name to delete
        """
        try:
            await self.context.persona_manager.delete_persona(name)
            yield event.plain_result(f"Deleted persona '{name}'.")
        except Exception as e:
            yield event.plain_result(f"Delete failed: {e}")

    @persona_gen_group.command("alias", alias={"别名"})
    @permission_type(PermissionType.ADMIN)
    async def gen_alias(self, event: AstrMessageEvent, name: str, aliases: str):
        """Set aliases for a persona.

        Args:
            name(string): Persona name
            aliases(string): Alias description (e.g. "also called Piggy")
        """
        existing = self.context.persona_manager.get_persona_v3_by_id(name)
        if not existing:
            yield event.plain_result(f"Persona '{name}' does not exist.")
            return

        prompt = existing.get('prompt', '')
        alias_text = f" {aliases}" if aliases else ""

        import re
        lines = prompt.split('\n')
        if lines:
            first_line = re.sub(r'（QQ：(\d+)）[^。\n]*', f'（QQ：\\1）{alias_text}', lines[0])
            lines[0] = first_line

        new_prompt = '\n'.join(lines)
        try:
            await self.context.persona_manager.update_persona(persona_id=name, system_prompt=new_prompt)
            yield event.plain_result(f"Updated aliases for persona '{name}'.")
        except Exception as e:
            yield event.plain_result(f"Update failed: {e}")

    async def terminate(self):
        pass
