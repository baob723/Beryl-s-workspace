#!/usr/bin/env python3
"""
清理 Discord 重复命令脚本
用于删除已存在的重复全局和服务器命令
"""

import asyncio
import discord
from discord import app_commands
from config import DISCORD_TOKEN, DISCORD_GUILD_ID

class CommandCleanupBot(discord.Client):
    def __init__(self):
        super().__init__(intents=discord.Intents.default())
        self.tree = app_commands.CommandTree(self)
        
    async def on_ready(self):
        print(f'Logged in as {self.user}')
        print('Starting command cleanup...\n')
        
        # 1. 清除全局命令
        print('1. Clearing GLOBAL commands...')
        try:
            await self.tree.sync()
            print('   ✓ Global commands cleared (synced to empty)')
        except Exception as e:
            print(f'   ✗ Error clearing global commands: {e}')
        
        # 2. 清除特定服务器的命令
        if DISCORD_GUILD_ID:
            print(f'\n2. Clearing GUILD commands for guild {DISCORD_GUILD_ID}...')
            try:
                guild = discord.Object(id=DISCORD_GUILD_ID)
                # 清除服务器命令的方法：同步空列表
                self.tree.clear_commands(guild=guild)
                await self.tree.sync(guild=guild)
                print('   ✓ Guild commands cleared')
            except Exception as e:
                print(f'   ✗ Error clearing guild commands: {e}')
        
        print('\n' + '='*50)
        print('Command cleanup completed!')
        print('Please wait 1-2 hours for global commands to propagate.')
        print('Then restart your bot normally.')
        print('='*50)
        
        await self.close()

async def main():
    if not DISCORD_TOKEN:
        print('Error: DISCORD_TOKEN not found in environment!')
        print('Please check your trc_bot.env file.')
        return
    
    print('='*50)
    print('Discord Command Cleanup Tool')
    print('='*50)
    print(f'Guild ID: {DISCORD_GUILD_ID or "Not set"}')
    print('='*50 + '\n')
    
    confirm = input('This will clear ALL commands from your bot.\n'
                    'You will need to restart the bot to re-register them.\n'
                    'Are you sure? (yes/no): ')
    
    if confirm.lower() != 'yes':
        print('Cancelled.')
        return
    
    bot = CommandCleanupBot()
    await bot.start(DISCORD_TOKEN)

if __name__ == '__main__':
    asyncio.run(main())
