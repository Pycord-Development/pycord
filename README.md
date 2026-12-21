<!-- start-logo -->

![Pycord](pycord.png)

<!-- end-logo -->

Pycord is a modern, easy to use, feature-rich, and async-ready API wrapper for Discord written in
Python.

<!-- start-main -->

![PyPI version info](https://img.shields.io/pypi/v/py-cord.svg?style=for-the-badge&logo=pypi&color=yellowgreen&logoColor=white)
![PyPI supported Python versions](https://img.shields.io/pypi/pyversions/py-cord.svg?style=for-the-badge&logo=python&logoColor=white)
![PyPI downloads](https://img.shields.io/pypi/dm/py-cord?color=blueviolet&logo=pypi&logoColor=white&style=for-the-badge)
![Latest release](https://img.shields.io/github/v/release/Pycord-Development/pycord?include_prereleases&label=Latest%20Release&logo=github&sort=semver&style=for-the-badge&logoColor=white)
![Discord server invite](https://img.shields.io/discord/881207955029110855?label=discord&style=for-the-badge&logo=discord&color=5865F2&logoColor=white)
![GitHub Sponsors](https://img.shields.io/github/sponsors/Pycord-Development?style=for-the-badge)

## Key Features

- Modern Pythonic API using `async` and `await`.
- Proper rate limit handling.
- Optimised for both speed and memory usage.
- Full application API support.

<!-- start-installing -->

## Installing

**Pycord supports Python 3.11 - 3.15.**

To install the base library, run the following command:

```sh
# Linux/macOS
$ python3 -m pip install -U py-cord

# Windows
$ py -3 -m pip install -U py-cord
```

Otherwise, to install optional packages for full voice support or speedup, run the following
command(s):

```sh
# Linux/macOS
$ python3 -m pip install -U "py-cord[voice]"
$ python3 -m pip install -U "py-cord[speed]"

# Windows
$ py -3 -m pip install -U py-cord[voice]
$ py -3 -m pip install -U py-cord[speed]
```

To clone and install the development version, do the following:

```sh
$ git clone https://github.com/Pycord-Development/pycord
$ cd pycord
$ python3 -m pip install -U .
```

Or, to install the development version directly from the repository:

```sh
# Linux/macOS
$ python3 -m pip install "py-cord @ git+https://github.com/Pycord-Development/pycord"

# Windows
$ py -3 -m pip install "py-cord @ git+https://github.com/Pycord-Development/pycord"
```

Pycord is managed with [uv](https://docs.astral.sh/uv/). If you want to contribute to Pycord, refer
to [CONTRIBUTING.md](https://github.com/Pycord-Development/pycord/blob/master/CONTRIBUTING.md) for
more information.

<!-- continue-main -->

### Optional Dependencies

- [davey](https://pypi.org/project/davey/), [PyNaCl](https://pypi.org/project/PyNaCl/) (for voice
  support)
- [aiodns](https://pypi.org/project/aiodns/), [brotli](https://pypi.org/project/brotli/) (for
  aiohttp speedup)
- [msgspec](https://pypi.org/project/msgspec/) (for json speedup)

Please note that while installing voice support on Linux, you must install the following packages
via your preferred package manager (e.g. `apt`, `dnf`, etc) BEFORE running the above commands:

- libffi-dev (or `libffi-devel` on some systems)
- python-dev (e.g. `python3.11-dev` for Python 3.11)

## Quick Example

```py
import discord

bot = discord.Bot()

@bot.slash_command()
async def hello(ctx: discord.ApplicationContext, name: str | None = None):
    name = name or ctx.author.name
    await ctx.respond(f"Hello {name}!")

@bot.user_command(name="Say Hi")
async def hi(ctx: discord.ApplicationContext, user: discord.User):
    await ctx.respond(f"{ctx.author.mention} says hi to {user.name}!")

bot.run(TOKEN)
```

You can find more code examples in the [examples](examples/) directory.

> [!WARNING]
> Make sure you do not reveal your bot token to anyone as it grants access to your bot.

## Useful Links

- [Documentation](https://docs.pycord.dev/en/master/index.html)
- [Official Guide](https://guide.pycord.dev)
- [Our Official Discord Server](https://pycord.dev/discord)
- [Official Discord Developers Server](https://discord.gg/discord-developers)
- [SonoLink, a high-performance Lavalink v4 wrapper for Python](https://github.com/sonolink/sonolink)

## Translations

![Translation Status](https://badges.awesome-crowdin.com/translation-200034237-5.png)

![Crowdin | Agile localization for tech companies](https://badges.crowdin.net/badge/dark/crowdin-on-light.png)
