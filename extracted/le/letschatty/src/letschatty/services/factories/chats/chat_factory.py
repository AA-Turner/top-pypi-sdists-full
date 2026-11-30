from letschatty.models.chat.chat import Chat
from letschatty.models.chat.client import Client
from letschatty.models.company.empresa import EmpresaModel
from letschatty.models.whatsapp.account_context import AccountContext
from letschatty.models.channels.request_account import RequestAccount
from letschatty.models.channels.channel_of import channel_of
from typing import Optional
from datetime import datetime
from zoneinfo import ZoneInfo


class ChatFactory:
    @staticmethod
    def from_json(chat_json: dict) -> Chat:
        """Un chat desde su documento de `chats`. Llega sin mensajes ni estados de workflow:
        esos los carga `ChatLoader` cuando hacen falta."""
        if isinstance(chat_json, Chat):
            return chat_json
        return Chat(**chat_json)

    @staticmethod
    def from_client(
        client: Client,
        empresa: EmpresaModel,
        channel_id: str,
        account: Optional[RequestAccount] = None,
    ) -> Chat:
        """Un chat nuevo de esta persona, con la persona cargada: al crearlo, `ChatAssetService.create`
        la busca en `clients` por su identidad y, si no existe, la da de alta. Sin mensajes:
        arranca con el resumen vacío.

        With a WhatsApp `account` (`AccountContext`), the chat belongs to that account: its `channel_id` is the
        account's number and its `bsuid` the person's BSUID in the account's portfolio (as always).

        With an account of another channel (Instagram: a `RequestAccount`), there is no number nor portfolio: the
        chat takes the `channel_id` the caller passes (`instagram_<ig_id>`), which must be of that channel
        (Instagram TDD §5, B2)."""
        now = datetime.now(ZoneInfo("UTC"))
        if account is not None and not isinstance(account, AccountContext):
            if not channel_id or channel_of(channel_id) != account.channel:
                raise ValueError(f"channel_id {channel_id!r} is not of the account's channel ({account.channel.value})")
            chat_channel_id, bsuid = channel_id, None
        elif account is not None:
            chat_channel_id, bsuid = account.channel_id, client.bsuid_for(account.portfolio_id)
        else:
            chat_channel_id, bsuid = channel_id, None
        chat = Chat(
            client_id=client.id,
            client=client.preview(),
            channel_id=chat_channel_id,
            account_id=account.account_id if account else None,
            bsuid=bsuid,
            company_id=empresa.id,
            created_at=now,
            updated_at=now,
        )
        chat.load_person(client)
        chat.load_messages([])
        chat.load_flow_states([])
        return chat
