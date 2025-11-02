import discord
from discord.ext import commands
from discord import app_commands
import requests
import random
import string
import asyncio
import json
import os

DISCORD_TOKEN = "MTQzNDE0NDcyOTcxNjQ5MDI3MA.GJnWwc.SdXpU8-RmcOZ1-42SafI-ergXhLRYz1DHmTbzM"
GITHUB_TOKEN = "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"
WHITELIST_ROLE_ID = 1433190184639266827
GIST_ID = "2bc900e25f81ded46c43119ab9d99755"

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)

class WhitelistSystem(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.user_keys_file = "user_keys.json"
        self.load_user_keys()
    
    def load_user_keys(self):
        try:
            if os.path.exists(self.user_keys_file):
                with open(self.user_keys_file, 'r') as f:
                    self.user_keys = json.load(f)
                    self.user_keys = {int(k): v for k, v in self.user_keys.items()}
            else:
                self.user_keys = {}
        except:
            self.user_keys = {}
    
    def save_user_keys(self):
        try:
            with open(self.user_keys_file, 'w') as f:
                json.dump(self.user_keys, f, indent=4)
        except Exception as e:
            print(f"Error saving user keys: {e}")
    
    def generate_key(self):
        part1 = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))
        part2 = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))
        return f"{part1}-HORIZON-{part2}"
    
    async def update_gist_keys(self, new_keys_list):
        try:
            update_data = {
                "files": {
                    "gistfile1.txt": {
                        "content": "\n".join(new_keys_list)
                    }
                }
            }
            
            headers = {
                "Authorization": f"token {GITHUB_TOKEN}",
                "Accept": "application/vnd.github.v3+json"
            }
            
            response = requests.patch(
                f"https://api.github.com/gists/{GIST_ID}", 
                headers=headers, 
                json=update_data
            )
            return response.status_code == 200
        except Exception as e:
            print(f"Error updating gist: {e}")
            return False
    
    async def get_current_keys(self):
        try:
            response = requests.get(f"https://gist.githubusercontent.com/kankan700z/{GIST_ID}/raw/")
            return [k.strip() for k in response.text.strip().split('\n') if k.strip()]
        except:
            return []
    
    async def sync_gist_with_mappings(self):
        active_keys = list(self.user_keys.values())
        return await self.update_gist_keys(active_keys)
    
    @app_commands.command(name="whitelist", description="Whitelist a user and generate key")
    @app_commands.checks.has_permissions(administrator=True)
    async def whitelist(self, interaction: discord.Interaction, user: discord.Member):
        await interaction.response.defer()
        
        try:
            existing_key = self.user_keys.get(user.id)
            
            if not existing_key:
                new_key = self.generate_key()
                self.user_keys[user.id] = new_key
                self.save_user_keys()
            else:
                new_key = existing_key
            
            sync_success = await self.sync_gist_with_mappings()
            
            if sync_success:
                role = interaction.guild.get_role(WHITELIST_ROLE_ID)
                if role:
                    await user.add_roles(role)
                
                embed = discord.Embed(
                    title="✅ User Whitelisted",
                    color=0x00ff00,
                    timestamp=discord.utils.utcnow()
                )
                embed.add_field(
                    name="👤 User", 
                    value=f"{user.mention} ({user.display_name})", 
                    inline=True
                )
                embed.add_field(
                    name="🔑 Key", 
                    value=f"`{new_key}`", 
                    inline=True
                )
                embed.add_field(
                    name="📊 Total Users", 
                    value=len(self.user_keys), 
                    inline=True
                )
                embed.set_footer(text="Horizon Whitelist System")
                
                await interaction.followup.send(embed=embed)
                
                try:
                    dm_embed = discord.Embed(
                        title="🎉 Whitelisted Successfully!",
                        description=f"**{user.display_name} whitelisted.**",
                        color=0x00ff00
                    )
                    dm_embed.add_field(
                        name="Your Key",
                        value=f"||{new_key}||",
                        inline=False
                    )
                    dm_embed.add_field(
                        name="**Rules**",
                        value="1. No Sharing [BAN & REVOKE]\n2. No Leaking [BAN & REVOKE]\n3. Diss The Project [BAN & REVOKE]\n4. Cry Abt Project [BAN & REVOKE]",
                        inline=False
                    )
                    dm_embed.set_footer(text="mwrkoy was here")
                    
                    await user.send(embed=dm_embed)
                except:
                    await interaction.followup.send(f"⚠️ Could not DM {user.mention}", ephemeral=True)
                    
            else:
                await interaction.followup.send("❌ Failed to sync with Gist. Try `/syncgist` later.")
                
        except Exception as e:
            await interaction.followup.send(f"❌ Error: {str(e)}")
    
    @app_commands.command(name="unwhitelist", description="Remove a user from whitelist and revoke key")
    @app_commands.checks.has_permissions(administrator=True)
    async def unwhitelist(self, interaction: discord.Interaction, user: discord.Member):
        await interaction.response.defer()
        
        try:
            role = interaction.guild.get_role(WHITELIST_ROLE_ID)
            if role and role in user.roles:
                await user.remove_roles(role)
            
            removed_key = None
            if user.id in self.user_keys:
                removed_key = self.user_keys[user.id]
                del self.user_keys[user.id]
                self.save_user_keys()
                
                await self.sync_gist_with_mappings()
            
            embed = discord.Embed(
                title="✅ User Unwhitelisted",
                color=0xff0000,
                timestamp=discord.utils.utcnow()
            )
            embed.add_field(
                name="👤 User", 
                value=f"{user.mention} ({user.display_name})", 
                inline=True
            )
            if removed_key:
                embed.add_field(
                    name="🔑 Key Revoked",
                    value=f"`{removed_key}`",
                    inline=True
                )
            embed.add_field(
                name="📊 Remaining Users",
                value=len(self.user_keys),
                inline=True
            )
            embed.set_footer(text="Horizon Whitelist System")
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            await interaction.followup.send(f"❌ Error: {str(e)}")
    
    @app_commands.command(name="viewkeys", description="View all whitelisted users and keys")
    @app_commands.checks.has_permissions(administrator=True)
    async def viewkeys(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        try:
            embed = discord.Embed(
                title="🔑 Whitelisted Users & Keys",
                color=0x0099ff,
                timestamp=discord.utils.utcnow()
            )
            
            if self.user_keys:
                users_text = "\n".join([f"<@{user_id}>: `{key}`" for user_id, key in self.user_keys.items()])
                embed.add_field(
                    name=f"Total Users: {len(self.user_keys)}",
                    value=users_text,
                    inline=False
                )
            else:
                embed.add_field(
                    name="No Whitelisted Users",
                    value="No users are currently whitelisted.",
                    inline=False
                )
            
            embed.set_footer(text="Horizon Key Management")
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            await interaction.followup.send(f"❌ Error: {str(e)}")
    
    @app_commands.command(name="removekey", description="Remove a specific user's key")
    @app_commands.checks.has_permissions(administrator=True)
    async def removekey(self, interaction: discord.Interaction, user: discord.Member):
        await interaction.response.defer()
        
        try:
            if user.id in self.user_keys:
                removed_key = self.user_keys[user.id]
                del self.user_keys[user.id]
                self.save_user_keys()
                
                await self.sync_gist_with_mappings()
                
                role = interaction.guild.get_role(WHITELIST_ROLE_ID)
                if role and role in user.roles:
                    await user.remove_roles(role)
                
                embed = discord.Embed(
                    title="✅ Key Removed",
                    description=f"Removed key for {user.mention}",
                    color=0x00ff00
                )
                embed.add_field(name="Revoked Key", value=f"`{removed_key}`", inline=True)
                embed.add_field(name="Remaining Users", value=len(self.user_keys), inline=True)
                await interaction.followup.send(embed=embed)
            else:
                await interaction.followup.send("❌ User not found in whitelist.")
                
        except Exception as e:
            await interaction.followup.send(f"❌ Error: {str(e)}")
    
    @app_commands.command(name="syncgist", description="Force sync Gist with current mappings")
    @app_commands.checks.has_permissions(administrator=True)
    async def syncgist(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        try:
            success = await self.sync_gist_with_mappings()
            if success:
                embed = discord.Embed(
                    title="✅ Gist Synced",
                    description=f"Gist updated with {len(self.user_keys)} keys",
                    color=0x00ff00
                )
                await interaction.followup.send(embed=embed)
            else:
                await interaction.followup.send("❌ Failed to sync Gist")
        except Exception as e:
            await interaction.followup.send(f"❌ Error: {str(e)}")

@bot.event
async def on_ready():
    print(f'✅ {bot.user} is now online!')
    print(f'🔗 Invite URL: https://discord.com/api/oauth2/authorize?client_id={bot.user.id}&permissions=8&scope=bot%20applications.commands')
    
    try:
        synced = await bot.tree.sync()
        print(f"✅ Synced {len(synced)} command(s)")
    except Exception as e:
        print(f"❌ Error syncing commands: {e}")

async def main():
    async with bot:
        await bot.add_cog(WhitelistSystem(bot))
        await bot.start(DISCORD_TOKEN)

if __name__ == "__main__":
    asyncio.run(main())