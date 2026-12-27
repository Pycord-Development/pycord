import discord
from discord.sinks import (
    M4ASink,
    MKASink,
    MKVSink,
    MP3Sink,
    MP4Sink,
    OGGSink,
    PCMSink,
    Sink,
    WaveSink,
)

bot = discord.Bot()

SINKS: dict[str, type[Sink]] = {
    "mp3": MP3Sink,
    "wav": WaveSink,
    "pcm": PCMSink,
    "ogg": OGGSink,
    "mka": MKASink,
    "mkv": MKVSink,
    "mp4": MP4Sink,
    "m4a": M4ASink,
}


@bot.slash_command()
@discord.option("encoding", str, choices=list(SINKS))
async def start(ctx: discord.ApplicationContext, encoding: str) -> None:
    """Record your voice channel."""
    if not ctx.author.voice or not ctx.author.voice.channel:
        await ctx.respond("You're not in a voice channel right now.")
        return
    if ctx.voice_client:
        await ctx.respond("I'm already in a voice channel.")
        return

    channel = ctx.channel

    async def finished(sink: Sink) -> None:
        await sink.vc.disconnect()
        files = [
            discord.File(audio.file, f"{user_id}.{sink.encoding}")
            for user_id, audio in sink.audio_data.items()
        ]
        await channel.send(
            f"Finished! Recorded audio for {", ".join(f"<@{user_id}>" for user_id in sink.audio_data)}.",
            files=files,
        )

    vc = await ctx.author.voice.channel.connect()
    vc.start_recording(SINKS[encoding](), finished)
    await ctx.respond("The recording has started!")


@bot.slash_command()
async def stop(ctx: discord.ApplicationContext) -> None:
    """Stop recording."""
    vc = ctx.voice_client
    if not isinstance(vc, discord.VoiceClient) or not vc.is_recording():
        await ctx.respond("I'm not recording right now.")
        return

    vc.stop_recording()
    await ctx.respond("The recording has stopped!")


bot.run("TOKEN")
