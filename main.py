import os 
import discord
import random
import string
from discord.ext import commands

# ---------- CONFIG ----------
STAFF_REVIEW_CHANNEL_ID = 1460957407860752405

THUMBNAIL_URL = "https://cdn.discordapp.com/icons/1159118348282503208/aba3167b76c403eed3e03b3dd62ff317.png?size=1024"

# ----------------------------
intents = discord.Intents.default()
intents.guilds = True
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

# ----------------------------
# UTIL
# ----------------------------
def generate_request_code() -> str:
    suffix = "".join(random.choices(string.ascii_uppercase + string.digits, k=6))
    return f"EVT-{suffix}"

# ----------------------------
# EVENT REQUEST MODAL
# ----------------------------
class EventRequestModal(discord.ui.Modal, title="Event Request"):
    title_input = discord.ui.TextInput(
        label="Event Title",
        max_length=100,
    )

    description_input = discord.ui.TextInput(
        label="Event Description / Details",
        style=discord.TextStyle.paragraph,
        max_length=2000,
    )

    async def on_submit(self, interaction: discord.Interaction):
        request_code = generate_request_code()

        embed = discord.Embed(
            title="CITY-31 • EVENT REQUEST",
            description="A new event request has been submitted for staff review.",
            color=0xF1C40F,
            timestamp=interaction.created_at
        )

        embed.add_field(name="Request ID", value=f"`{request_code}`", inline=False)
        embed.add_field(name="Event Title", value=self.title_input.value, inline=False)
        embed.add_field(name="Description", value=self.description_input.value, inline=False)

        embed.set_author(
            name=f"Requested by {interaction.user}",
            icon_url=interaction.user.display_avatar.url
        )

        embed.set_thumbnail(url=THUMBNAIL_URL)
        embed.set_footer(text=f"User ID: {interaction.user.id}")

        channel = bot.get_channel(STAFF_REVIEW_CHANNEL_ID)
        if not channel:
            await interaction.response.send_message(
                "Staff review channel not found.",
                ephemeral=True
            )
            return

        view = StaffDecisionView(
            requester_id=interaction.user.id,
            request_code=request_code,
            event_title=self.title_input.value
        )

        await channel.send(embed=embed, view=view)

        await interaction.response.send_message(
            f"Event request submitted successfully.\nRequest ID: `{request_code}`",
            ephemeral=True
        )

# ----------------------------
# STAFF DECISION VIEW
# ----------------------------
class StaffDecisionView(discord.ui.View):
    def __init__(self, requester_id: int, request_code: str, event_title: str):
        super().__init__(timeout=None)
        self.requester_id = requester_id
        self.request_code = request_code
        self.event_title = event_title

    async def disable_buttons(self, interaction):
        for item in self.children:
            item.disabled = True
        await interaction.message.edit(view=self)

    async def send_dm_embed(self, embed: discord.Embed):
        try:
            user = await bot.fetch_user(self.requester_id)
            await user.send(embed=embed)
        except discord.Forbidden:
            pass

    # ---------- APPROVE ----------
    @discord.ui.button(label="Approve", style=discord.ButtonStyle.green)
    async def approve(self, interaction: discord.Interaction, button: discord.ui.Button):

        dm_embed = discord.Embed(
            title="Your event request has been approved",
            description=(
                f'Your event request "{self.event_title}" has been approved.\n\n'
                f"Please plan your event with {interaction.user.mention},"
            ),
            color=0x2ECC71
        )

        dm_embed.set_footer(text=f"Request ID: {self.request_code}")

        await self.send_dm_embed(dm_embed)

        embed = interaction.message.embeds[0]
        embed.color = 0x2ECC71
        embed.add_field(
            name="Status",
            value=f"Approved by {interaction.user.mention}",
            inline=False
        )

        await interaction.message.edit(embed=embed)
        await self.disable_buttons(interaction)
        await interaction.response.send_message("Approved.", ephemeral=True)

    # ---------- DENY (ANONYMOUS) ----------
    @discord.ui.button(label="Deny", style=discord.ButtonStyle.red)
    async def deny(self, interaction: discord.Interaction, button: discord.ui.Button):

        dm_embed = discord.Embed(
            title="Your event request has been denied",
            description=(
                f'Your event request "{self.event_title}" has been denied.\n\n'
                "If you believe this was a mistake, you may DM a EvS"
            ),
            color=0xE74C3C
        )

        dm_embed.set_footer(text=f"Request ID: {self.request_code}")

        await self.send_dm_embed(dm_embed)

        embed = interaction.message.embeds[0]
        embed.color = 0xE74C3C
        embed.add_field(
            name="Status",
            value=f"Denied by {interaction.user.mention}",
            inline=False
        )

        await interaction.message.edit(embed=embed)
        await self.disable_buttons(interaction)
        await interaction.response.send_message("Denied.", ephemeral=True)

    # ---------- DENY WITH REASON ----------
    @discord.ui.button(label="Deny w/ Reason", style=discord.ButtonStyle.gray)
    async def deny_reason(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(DenyReasonModal(self))

# ----------------------------
# DENY REASON MODAL
# ----------------------------
class DenyReasonModal(discord.ui.Modal, title="Deny Event Request"):
    reason = discord.ui.TextInput(
        label="Reason for denial",
        style=discord.TextStyle.paragraph,
        max_length=1000,
    )

    def __init__(self, view: StaffDecisionView):
        super().__init__()
        self.view = view

    async def on_submit(self, interaction: discord.Interaction):

        dm_embed = discord.Embed(
            title="Your event request has been denied",
            description=(
                f'Your event request "{self.view.event_title}" has been denied.\n\n'
                f"Reason:\n{self.reason.value}"
            ),
            color=0xE74C3C
        )

        dm_embed.set_footer(text=f"Request ID: {self.view.request_code}")

        await self.view.send_dm_embed(dm_embed)

        embed = interaction.message.embeds[0]
        embed.color = 0xE74C3C
        embed.add_field(
            name="Status",
            value=f"Denied\nReason: {self.reason.value}",
            inline=False
        )

        await interaction.message.edit(embed=embed)
        await self.view.disable_buttons(interaction)
        await interaction.response.send_message("Denied with reason.", ephemeral=True)

# ----------------------------
# SLASH COMMAND
# ----------------------------
@bot.tree.command(name="eventrequest", description="Request a custom event.")
async def event(interaction: discord.Interaction):
    await interaction.response.send_modal(EventRequestModal())

# ----------------------------
# READY
# ----------------------------
@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")
    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} commands.")
    except Exception as e:
        print(e)

# ----------------------------
# RUN
# ----------------------------
import os
bot.run(os.getenv("BOT_TOKEN"))

