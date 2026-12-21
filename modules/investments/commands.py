import discord
from discord.ext import commands
import math

from core import logging as logger
from core import rules

from modules.economy import service as EconomyService
from modules.investments import service as InvestmentsService
from modules.investments.tasks import update_market

from utils.helpers import interpret_input_value

from config import BOT_PREFIX, MONEY_ICON, BANCO_CENTRAL, CGF

class investments(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

#---------------------------------------------------------------
    @commands.hybrid_command(name="mercado", description="Veja o mercado de investimentos", aliases=["market"])
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def mercado(self, ctx):
        update_market(all=False)
        market = InvestmentsService.market

        currencies = ""
        shares = ""
        bonds = ""

        for name, data in market.items():
            value = data.get("value", 0)
            last_value = data.get("last_value", 0)

            stonks_emoji = None       
            if value > last_value: stonks_emoji = "<:Stonks:1532493283748614206>"
            elif value < last_value: stonks_emoji = "<:NotStonks:1532493350614335611>"
            else: stonks_emoji = "<:Ice:1532538728244056125>"

            if data.get("category") == "share":
                shares = shares + f"**{name}**\n`{data.get("code")}` `↩️{MONEY_ICON}{last_value:.4f}` `{MONEY_ICON}{value:.4f}`{stonks_emoji}\n"
            elif data.get("category") == "currency":
                currencies = currencies + f"**{name}**\n`{data.get("code")}` `↩️{MONEY_ICON}{last_value:.4f}` `{MONEY_ICON}{value:.4f}`{stonks_emoji}\n"
            elif data.get("category") == "bond":
                    bonds = bonds + f"**{name}**\n`{data.get("code")}` `{(data.get("value")-1)*100:.2f}%`\n"

        market_embed = discord.Embed(title="Mercado/Bolsa de valores", description=f"`{BOT_PREFIX}investir <code> <amount>` `{BOT_PREFIX}negociar <code> <amount>` `{BOT_PREFIX}investimentos <@user>`")
        market_embed.add_field(name="Moedas", value=currencies)
        market_embed.add_field(name="Ações", value=shares, inline=False)
        market_embed.add_field(name="Títulos", value=bonds,  inline=False)
        market_embed.set_footer(text=f"{ctx.author.display_name}/{ctx.author.id} - Atualiza a cada 3 horas")
        await ctx.send(embed=market_embed)

#---------------------------------------------------------------
    @commands.hybrid_command(name="investir", description="Faça investimentos")
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def investir(self, ctx, code: str, amount):
        update_market(all=False)
        amount = interpret_input_value(amount)
        if isinstance(amount, int): 
            if amount <= 0: return
        else: return await ctx.reply("Nao tem all pois fiquei com preguica é muito complexo botar especificamente aq ops")

        user_id = ctx.author.id
        market = InvestmentsService.market
        code = code.upper()
     
        for name, data in market.items():
               item_code = data.get("code")
               if not item_code: continue

               if item_code.upper() == code:

                    if data.get("category") == "bond":
                        if not rules.load_rules()["titulos_do_governo"]: await ctx.send("Os Títulos estão congelados!!")
                        value = 1
                    else: 
                        if not rules.load_rules()["investir"]: await ctx.send("Esta ação está ilegalizada!!") 
                        value = data.get("value")
                    price = value*amount
                    investors = market[name].get("investors")
 
                    if price < 1: return await ctx.reply(f"`{MONEY_ICON}{price}` o valor final não pode ser menor que `{MONEY_ICON}1`")
                    price = math.ceil(price)

                    if price < 100: return await ctx.reply(f"Total: `{MONEY_ICON}{price}` você tem que investir pelo menos `{MONEY_ICON}100`")
                    user_money = EconomyService.get_user_money(user_id)
                    if user_money < price: return await ctx.reply(f"Você não tem `{MONEY_ICON}{price}` pobre (faltam `{MONEY_ICON}{user_money-price}`)")

                    if data.get("category") != "bond": EconomyService.add_user_money(user_id, -price)
                    else:
                        if data.get("type") == "bancocentral": EconomyService.money_transaction(user_id, BANCO_CENTRAL, price)
                        if data.get("type") == "cgf": EconomyService.money_transaction(user_id, CGF, price)

                    if not investors.get(str(user_id)): investors[str(user_id)] = amount
                    else: investors[str(user_id)] += amount 

                    InvestmentsService.market = market
                    InvestmentsService.save_market(market)
  
                    await ctx.reply(f"Você comprou `{code} {amount}x` por `{MONEY_ICON}{price}`")
                    logger.action(f"Investir: {user_id} {code} {amount}x")
                    return

        await ctx.reply(f"`{code}` não encontrado `{BOT_PREFIX}mercado`")

#---------------------------------------------------------------
    @commands.hybrid_command(name="investimentos", description="Veja seus investimentos")
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def investimentos(self, ctx, user: discord.User = None):
        update_market(all=False)
        if not user: user = ctx.author
        else: 
            if user.bot == True: return

        user_id = user.id
        market = InvestmentsService.market
        total_value = 0
        total_last = 0
        stonks_emoji = None   

        investments = ""
        for name, data in market.items():
                investors = data.get("investors")
                if not investors: continue

                if str(user_id) in investors:
                    if data.get("category") == "bond":
                        code = data.get("code")
                        amount = investors[str(user_id)]
                        value = amount
                        last_value = math.floor(amount/data.get("value"))
                        total_value += value
                        total_last += last_value
                        print(data.get("value"))
        
                        if value > last_value: stonks_emoji = "<:Stonks:1532493283748614206>"
                        elif value < last_value: stonks_emoji = "<:NotStonks:1532493350614335611>"
                        else: stonks_emoji = "<:Ice:1532538728244056125>"

                        text = f"**{name}** `{code} {amount}x` `↩️{MONEY_ICON}{last_value}` `{MONEY_ICON}{value}`{stonks_emoji}\n"
                    else:
                        code = data.get("code")
                        amount = investors[str(user_id)]
                        value = math.floor(data.get("value")*amount)
                        last_value = math.floor(data.get("last_value")*amount)
                        total_value += value
                        total_last += last_value
        
                        if value > last_value: stonks_emoji = "<:Stonks:1532493283748614206>"
                        elif value < last_value: stonks_emoji = "<:NotStonks:1532493350614335611>"
                        else: stonks_emoji = "<:Ice:1532538728244056125>"

                        text = f"**{name}** `{code} {amount}x` `↩️{MONEY_ICON}{last_value}` `{MONEY_ICON}{value}`{stonks_emoji}\n"
                    investments = investments + text

        if not investments: return await ctx.reply("Você não tem investimentos")

        if total_value > total_last: stonks_emoji = "<:Stonks:1532493283748614206>"
        elif total_value < total_last: stonks_emoji = "<:NotStonks:1532493350614335611>"
        else: stonks_emoji = "<:Ice:1532538728244056125>"

        investments = investments + f"\n **TOTAL:** `↩️{MONEY_ICON}{total_last}` `{MONEY_ICON}{total_value}`{stonks_emoji}"

        investments_embed = discord.Embed(title="Investimentos", description=investments)
        investments_embed.set_thumbnail(url=user.avatar.url)
        investments_embed.set_footer(text=f"{ctx.author.display_name}/{ctx.author.id}")
        await ctx.reply(embed=investments_embed)
        
#---------------------------------------------------------------
    @commands.hybrid_command(name="negociar", description="Venda investimentos")
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def negociar(self, ctx, code: str, amount: int):
         update_market(all=False)
         
         amount = interpret_input_value(amount)
         if isinstance(amount, int): 
            if amount <= 0: return
         else: return await ctx.reply("Nao tem all pois fiquei com preguica é muito complexo botar especificamente aq ops")
        
         user_id = ctx.author.id
         market = InvestmentsService.market
         code = code.upper()

         for name, data in market.items():
            item_code = data.get("code")
            if not item_code: continue
         
            if item_code.upper() == code:
                investors = market[name].get("investors")
                if data.get("category") == "bond":
                    if not rules.load_rules()["titulos_do_governo"]: await ctx.send("Os Títulos estão congelados!!")
                    item_value = 1
                else:
                    if not rules.load_rules()["negociar"]: await ctx.send("Esta ação está ilegalizada!!") 
                    item_value = market[name].get("value")

                value = math.floor(item_value*amount)
                if not investors or not str(user_id) in investors: return await ctx.send(f"Você não tem `{code}`")

                quant = investors[str(user_id)]
                if quant-amount < 0: return await ctx.reply(f"Você tem apenas `{code} {quant}x`")

                investors[str(user_id)] = quant - amount
                if investors[str(user_id)] <= 0: del investors[str(user_id)]

                if data.get("category") != "bond": EconomyService.add_user_money(user_id, value)
                else:
                    if data.get("type") == "bancocentral": EconomyService.money_transaction(BANCO_CENTRAL, user_id, value)
                    if data.get("type") == "cgf": EconomyService.money_transaction(CGF, user_id, value)
                
                InvestmentsService.market = market
                InvestmentsService.save_market(market)

                await ctx.reply(f"Você vendeu `{code} {amount}x` por `{MONEY_ICON}{value}`")
                logger.action(f"Negociar: {user_id} {code} {amount}")

# ======================================================================
async def setup(bot: commands.Bot):
    print("[+] Module investments loaded")
    await bot.add_cog(investments(bot))