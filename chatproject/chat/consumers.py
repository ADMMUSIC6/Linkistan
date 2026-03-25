import json
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth.models import User
from chat.models import Message, Profile
from channels.db import database_sync_to_async


class ChatConsumer(AsyncWebsocketConsumer):

    async def connect(self):

        self.other_username = self.scope["url_route"]["kwargs"]["username"]
        self.user = self.scope["user"]

        users = sorted([self.user.username, self.other_username])
        self.room_name = f"chat_{users[0]}_{users[1]}"

        # join room
        await self.channel_layer.group_add(
            self.room_name,
            self.channel_name
        )

        # set online
        await database_sync_to_async(Profile.objects.filter(user=self.user).update)(
            is_online=True
        )

        await self.accept()

    async def disconnect(self, close_code):

        # leave room
        await self.channel_layer.group_discard(
            self.room_name,
            self.channel_name
        )

        # set offline
        await database_sync_to_async(Profile.objects.filter(user=self.user).update)(
            is_online=False
        )

    async def receive(self, text_data):

        data = json.loads(text_data)

        message = data["message"]

        sender_user = self.user
        receiver_user = await database_sync_to_async(User.objects.get)(
            username=self.other_username
        )

        # ✅ SAVE MESSAGE (FIXED)
        await database_sync_to_async(Message.objects.create)(
            sender=sender_user,
            receiver=receiver_user,
            message=message
        )

        # send to room
        await self.channel_layer.group_send(
            self.room_name,
            {
                "type": "chat_message",
                "message": message,
                "sender": sender_user.username
            }
        )

    async def chat_message(self, event):

        await self.send(
            text_data=json.dumps({
                "message": event["message"],
                "sender": event["sender"]
            })
        )