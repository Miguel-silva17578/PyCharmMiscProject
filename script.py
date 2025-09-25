import cryptg
assert cryptg  # força o PyCharm a considerar como usado

from telethon import TelegramClient
from telethon.tl.functions.channels import JoinChannelRequest
from telethon.tl.types import MessageMediaDocument, DocumentAttributeVideo, InputMessagesFilterVideo
from tqdm import tqdm
import os
import json

from telethon.crypto import aes
print(f"🔍 AES engine: {aes.__file__}")

def check_cryptg():
    try:

        print("📦 cryptg está instalado.")
    except ImportError:
        print("❌ cryptg NÃO está instalado.")
        print("💡 Para instalar com turbo no Windows:")
        print("    pip install --upgrade pip setuptools wheel")
        print("    pip install cryptg --no-binary :all:")
        return False

    try:

        print(f"🔍 Implementação AES carregada de: {aes.__file__}")
        if "cryptg" in aes.__file__.lower():
            print("🚀 cryptg ativo e acelerando as operações do Telethon!")
            return True
        else:
            print("🐢 cryptg instalado mas Telethon está usando AES puro (pyaes).")
            print("💡 Para ativar:")
            print("    - Feche e reabra o Python/IDE")
            print("    - Garanta que Rust + Build Tools estão instalados")
            print("    - Reinstale o cryptg com:")
            print("      pip uninstall cryptg -y")
            print("      pip install cryptg --no-binary :all:")
            return False
    except Exception as e:
        print(f"⚠️ Não foi possível verificar se o Telethon usa o cryptg: {e}")
        return False

# Executa a checagem antes de rodar o resto do script
check_cryptg()


# === CONFIGURAÇÕES ===
api_id = '0000000000' # insira o api hash e id obtidos em https://my.telegram.org/apps
api_hash = '0000000' # insira aqui seu api hash
phone_number = '00000000' # insira aqui seu número de telefone
canal = "0000000000" # insira aqui o @ do canal

download_folder = r"F:\pokemon"
os.makedirs(download_folder, exist_ok=True)

progresso_file = "progresso.json"
QTD_MAXIMA = 99999  # 0 ou None = ilimitado
# 🔧 Força o uso do cryptg como engine de criptografia
try:
    import cryptg
    use_cryptg = True
except ImportError:
    use_cryptg = False

client = TelegramClient("session", api_id, api_hash)

def is_video(message):
    if isinstance(message.media, MessageMediaDocument):
        for attr in message.media.document.attributes or []:
            if isinstance(attr, DocumentAttributeVideo):
                return True
    return False

def criar_callback(message_id):
    barra = tqdm(total=0, unit='B', unit_scale=True, desc=f"⬇️ ID {message_id}", leave=False)
    def callback(current, total):
        barra.total = total
        barra.n = current
        barra.refresh()
    return callback

async def main():
    await client.start(phone_number)
    print("✅ Conectado ao Telegram")

    try:
        await client(JoinChannelRequest(canal))
        print(f"📲 Entrou no canal @{canal}")
    except Exception:
        print("⚠️ Já está no canal ou não foi necessário entrar")

    # Descobre o ID mais antigo visível
    oldest = await client.get_messages(canal, reverse=True, limit=1)
    if not oldest:
        print("⚠️ Canal vazio ou sem acesso.")
        return
    oldest_id = oldest[0].id

    # Retomar do progresso salvo ou iniciar do mais antigo visível
    if os.path.exists(progresso_file):
        with open(progresso_file, "r") as f:
            progresso = json.load(f)
        first_id = progresso.get("first_id", 0)  # retoma do ponto salvo
        print(f"🔁 Retomando a partir do ID {first_id + 1}")
    else:
        first_id = oldest_id - 1  # inicia do vídeo mais antigo visível
        print(f"🆕 Iniciando do vídeo mais antigo (ID {oldest_id})")

    count_baixados = 0

    # Itera do mais antigo ao mais novo
    async for message in client.iter_messages(
        canal,
        reverse=True,            # ordem cronológica
        min_id=first_id,         # pega apenas mensagens mais recentes que o ponto salvo
        filter=InputMessagesFilterVideo
    ):
        if QTD_MAXIMA and count_baixados >= QTD_MAXIMA:
            break

        try:
            if not is_video(message):
                print(f"⚠️ Ignorado (não é vídeo) ID {message.id}")
                continue

            print(f"\n📥 Baixando vídeo ID: {message.id}")
            filename = await client.download_media(
                message,
                file=download_folder,
                progress_callback=criar_callback(message.id)
            )

            if filename:
                print(f"✔️ Salvo: {filename}")
                # Atualiza first_id após baixar
                first_id = message.id
                count_baixados += 1
                with open(progresso_file, "w") as f:
                    json.dump({"first_id": first_id}, f)
            else:
                print(f"⚠️ Nada salvo no ID {message.id}")

        except Exception as e:
            print(f"⚠️ Erro na mensagem ID {message.id}: {e}")
            continue  # continua para a próxima mensagem

    print(f"🏁 Finalizado — {count_baixados} vídeos baixados.")

with client:
    client.loop.run_until_complete(main())
