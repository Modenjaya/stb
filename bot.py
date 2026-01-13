import asyncio, random, json, pytz, re, os, string
from datetime import datetime, timezone
from aiohttp import ClientSession, ClientTimeout, ClientResponseError, BasicAuth
from aiohttp_socks import ProxyConnector
from fake_useragent import FakeUserAgent
from eth_account import Account
from eth_account.messages import encode_defunct
from eth_utils import to_hex
from colorama import *

# Inisialisasi warna
init(autoreset=True)
wib = pytz.timezone("Asia/Jakarta")

class Stobix:

    def __init__(self):
        self.BASE_API = "https://api.stobix.com/v1"
        self.HEADERS = {}
        self.proxies = []
        self.proxy_index = 0
        self.account_proxies = {}
        self.auth_tokens = {}

    # ================= UTIL =================

    def log(self, msg):
        print(
            f"{Fore.CYAN + Style.BRIGHT}[ {datetime.now().astimezone(wib).strftime('%x %X %Z')} ]{Style.RESET_ALL}"
            f"{Fore.WHITE + Style.BRIGHT} | {Style.RESET_ALL}{msg}",
            flush=True
        )

    def clear(self):
        os.system("cls" if os.name == "nt" else "clear")

    def mask(self, addr):
        return addr[:6] + "******" + addr[-4:]

    def format_seconds(self, s):
        h, r = divmod(s, 3600)
        m, s = divmod(r, 60)
        return f"{int(h):02}:{int(m):02}:{int(s):02}"

    def generate_random_x(self):
        """Menghasilkan link twitter random"""
        names = ["cryptojack", "web3nime", "degenslayer", "etherking", "solanaboy", "berachain_id", "dansyk_x", "stobix_fan"]
        random_name = random.choice(names) + str(random.randint(10, 999))
        return f"https://x.com/{random_name}"

    # ================= ACCOUNT =================

    def load_accounts(self):
        accs = []
        for f in ["accounts.txt", "pknew.txt"]:
            if os.path.exists(f):
                with open(f) as fh:
                    accs.extend(line.strip() for line in fh if line.strip())
        return list(dict.fromkeys(accs))

    def create_wallets(self, n):
        with open("pknew.txt", "a") as f:
            for _ in range(n):
                acct = Account.create()
                f.write(acct.key.hex() + "\n")
        self.log(f"{Fore.GREEN}Created {n} wallet(s) → pknew.txt{Style.RESET_ALL}")

    def address_from_pk(self, pk):
        try:
            return Account.from_key(pk).address
        except:
            return None

    # ================= PROXY =================

    def load_proxies(self):
        if not os.path.exists("proxy.txt"):
            self.log(f"{Fore.YELLOW}File proxy.txt Not Found.{Style.RESET_ALL}")
            return
        with open("proxy.txt") as f:
            self.proxies = [x.strip() for x in f if x.strip()]

    def get_proxy(self, addr):
        if not self.proxies:
            return None
        if addr not in self.account_proxies:
            self.account_proxies[addr] = self.proxies[self.proxy_index]
            self.proxy_index = (self.proxy_index + 1) % len(self.proxies)
        return self.account_proxies[addr]

    def build_proxy(self, p):
        if not p:
            return None, None, None
        if p.startswith("socks"):
            return ProxyConnector.from_url(p), None, None
        if "@" in p:
            m = re.match(r"http://(.*?):(.*?)@(.*)", p)
            if m:
                u, pw, host = m.groups()
                return None, f"http://{host}", BasicAuth(u, pw)
        return None, p, None

    # ================= AUTH =================

    async def auth_nonce(self, addr, proxy):
        url = f"{self.BASE_API}/auth/nonce"
        data = json.dumps({"address": addr})
        headers = {**self.HEADERS[addr], "Content-Type": "application/json"}
        for attempt in range(5):
            try:
                conn, px, pxa = self.build_proxy(proxy)
                async with ClientSession(connector=conn, timeout=ClientTimeout(60)) as s:
                    async with s.post(url, headers=headers, data=data, proxy=px, proxy_auth=pxa) as r:
                        if r.status == 429:
                            await asyncio.sleep(8 + attempt * 5)
                            continue
                        r.raise_for_status()
                        return await r.json()
            except:
                await asyncio.sleep(3)
        return None

    async def auth_verify(self, pk, addr, nonce, proxy):
        msg = encode_defunct(text=nonce["message"])
        sig = to_hex(Account.sign_message(msg, private_key=pk).signature)
        data = json.dumps({"nonce": nonce["nonce"], "signature": sig})
        headers = {**self.HEADERS[addr], "Content-Type": "application/json"}
        conn, px, pxa = self.build_proxy(proxy)
        async with ClientSession(connector=conn, timeout=ClientTimeout(60)) as s:
            async with s.post(f"{self.BASE_API}/auth/web3/verify", headers=headers, data=data, proxy=px, proxy_auth=pxa) as r:
                r.raise_for_status()
                self.auth_tokens[addr] = (await r.json())["token"]

    # ================= API =================

    async def update_twitter_profile(self, addr, proxy):
        """Menyisipkan Twitter Profile sebelum Claim"""
        url = f"{self.BASE_API}/loyalty/me"
        headers = {
            **self.HEADERS[addr], 
            "Authorization": f"Bearer {self.auth_tokens[addr]}",
            "Content-Type": "application/json"
        }
        payload = {"twitter": self.generate_random_x()}
        conn, px, pxa = self.build_proxy(proxy)
        try:
            async with ClientSession(connector=conn) as s:
                async with s.put(url, headers=headers, json=payload, proxy=px, proxy_auth=pxa) as r:
                    return r.status in [200, 204]
        except:
            return False

    async def get_loyalty(self, addr, proxy):
        headers = {**self.HEADERS[addr], "Authorization": f"Bearer {self.auth_tokens[addr]}"}
        conn, px, pxa = self.build_proxy(proxy)
        async with ClientSession(connector=conn, timeout=ClientTimeout(60)) as s:
            async with s.get(f"{self.BASE_API}/loyalty", headers=headers, proxy=px, proxy_auth=pxa) as r:
                r.raise_for_status()
                return await r.json()

    async def post_empty(self, url, addr, proxy):
        headers = {
            **self.HEADERS[addr],
            "Authorization": f"Bearer {self.auth_tokens[addr]}",
            "Content-Length": "0"
        }
        conn, px, pxa = self.build_proxy(proxy)
        async with ClientSession(connector=conn, timeout=ClientTimeout(60)) as s:
            async with s.post(url, headers=headers, proxy=px, proxy_auth=pxa) as r:
                return r.status, await r.json()

    async def post_json(self, url, addr, proxy, payload):
        headers = {
            **self.HEADERS[addr],
            "Authorization": f"Bearer {self.auth_tokens[addr]}",
            "Content-Type": "application/json"
        }
        conn, px, pxa = self.build_proxy(proxy)
        async with ClientSession(connector=conn, timeout=ClientTimeout(60)) as s:
            async with s.post(url, headers=headers, json=payload, proxy=px, proxy_auth=pxa) as r:
                return await r.json()

    # ================= PROCESS =================

    async def process_account(self, pk, use_proxy):
        addr = self.address_from_pk(pk)
        if not addr: return
        proxy = self.get_proxy(addr) if use_proxy else None

        self.log(f"=========================[ {self.mask(addr)} ]=========================")
        self.log(f"Proxy  : {proxy}")

        self.HEADERS[addr] = {
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "id-ID,id;q=0.9",
            "Origin": "https://app.stobix.com",
            "Referer": "https://app.stobix.com/",
            "User-Agent": FakeUserAgent().random
        }

        nonce = await self.auth_nonce(addr, proxy)
        if not nonce:
            self.log("Failed get nonce")
            return

        await self.auth_verify(pk, addr, nonce, proxy)
        self.log("Status : Login Success")

        data = await self.get_loyalty(addr, proxy)
        user = data["user"]
        self.log(f"Balance: {user['points']} $SBXP")
        self.log("Mining :")

        # LOGIK MINING & AUTO PUT TWITTER
        if not user["miningStartedAt"]:
            self.log("    Status: Ready to Start")
            await self.post_empty(f"{self.BASE_API}/loyalty/points/mine", addr, proxy)
            self.log("    Start : Success")

        elif user["miningClaimAt"]:
            claim_dt = datetime.fromisoformat(user["miningClaimAt"].replace("Z", "+00:00"))
            if datetime.now(timezone.utc) > claim_dt:
                self.log("    Status: Ready to Claim")
                
                # Coba Claim
                status, res = await self.post_empty(f"{self.BASE_API}/loyalty/points/claim", addr, proxy)
                
                # Jika butuh Twitter (Bad Request / X_REQUIRED)
                if status == 400 and "X_REQUIRED" in str(res):
                    self.log(f"{Fore.YELLOW}    Action: Twitter required. Linking random X profile...{Style.RESET_ALL}")
                    if await self.update_twitter_profile(addr, proxy):
                        self.log("    X Link: Success")
                        # Ulangi Claim
                        status, res = await self.post_empty(f"{self.BASE_API}/loyalty/points/claim", addr, proxy)
                        if status == 200:
                            self.log(f"{Fore.GREEN}    Claim : Success (After X Link){Style.RESET_ALL}")
                            await self.post_empty(f"{self.BASE_API}/loyalty/points/mine", addr, proxy)
                            self.log("    Start : Success (New Cycle)")
                    else:
                        self.log(f"{Fore.RED}    X Link: Failed{Style.RESET_ALL}")
                elif status == 200:
                    self.log(f"{Fore.GREEN}    Claim : Success{Style.RESET_ALL}")
                    await self.post_empty(f"{self.BASE_API}/loyalty/points/mine", addr, proxy)
                    self.log("    Start : Success (New Cycle)")
                else:
                    self.log(f"    Claim : Not Ready / Error {res}")
            else:
                self.log("    Status: Still Mining")

        # PROSES TASKS
        self.log("Tasks  :")
        tasks = data.get("tasks", [])
        if not tasks:
            self.log("    No tasks available.")
        
        for task in tasks:
            if task.get("claimedAt"):
                self.log(f" ● {task['id']} Already Completed")
                continue

            try:
                await self.post_json(
                    f"{self.BASE_API}/loyalty/tasks/claim",
                    addr,
                    proxy,
                    {"taskId": task["id"]}
                )
                self.log(f" ● {task['id']} {Fore.GREEN}Claimed{Style.RESET_ALL}")
            except:
                self.log(f" ● {task['id']} Not Ready / Skipped")

        await asyncio.sleep(random.uniform(2, 3))

    # ================= MAIN =================

    async def main(self):
        use_proxy = False
        if os.path.exists("proxy.txt"):
            use_proxy = True
            self.load_proxies()

        accounts = self.load_accounts()
        if not accounts:
            self.log("No accounts found. Create wallet? (y/n)")
            return

        while True:
            self.clear()
            self.log(f"Account's Total: {len(accounts)}")

            for pk in accounts:
                try:
                    await self.process_account(pk, use_proxy)
                    await asyncio.sleep(random.uniform(5, 8))
                except Exception as e:
                    self.log(f"Error: {e}")

            self.log("=" * 70)
            delay = 8 * 60 * 60
            while delay > 0:
                print(f"[ Wait for {self.format_seconds(delay)} ... ]", end="\r")
                await asyncio.sleep(1)
                delay -= 1

if __name__ == "__main__":
    try:
        asyncio.run(Stobix().main())
    except KeyboardInterrupt:
        print("\n[ EXIT ] Stobix App - BOT")
