import os
from dotenv import load_dotenv

load_dotenv()

DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")

BOT_PREFIX = "!"

MONEY_ICON = "🪙"
AURA_ICON = "✨"
VAULT_ICON = "<:safe:1179377954032201749>"
VAULT_DEFAULT_LIMIT = 2000

BANCO_CENTRAL = 1130974954205225041 # Id da conta usada como BANCO CENTRAL (nesse caso o ID do proprio bot)
CGF = 1034939047954628628

SERVERS_ID = [1514453067574284432, 1021078777385730049] # Servidores nos quais o bot vai aceitar interagir
MODO_PUBLICO = True # Permite o bot funcionar em servidores fora da lista

LOG_CHANNEL = 1021078777830322176 # Canal onde serao enviadas as logs
GENERAL_CHANNEL = 1021078777830322176 # Canal onde o wordle vai escolher a palavra diaria

ERROR_HANDLING = False # Pra debug é melhor deixar como false pois ficara mais claro onde estao os 
ON_MESSAGE_BYPASS_EXCEPTIONS_ID = [974297735559806986, 569277281046888488] # Deixar certos ids poderem user o bot sem passar pela verificacao do on_message. Ids dos bots entrosa e socrates