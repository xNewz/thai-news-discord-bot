import json

import aiohttp
import discord
from discord.ext import commands


class PM25(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def get_data(self, latitude, longitude):
        url = (
            "https://air-quality-api.open-meteo.com/v1/air-quality"
            f"?latitude={latitude}&longitude={longitude}"
            "&current=pm2_5,us_aqi_pm2_5&timezone=Asia%2FBangkok"
        )
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                response.raise_for_status()
                return json.loads(await response.text())

    async def get_location_name(self, latitude, longitude):
        url = (
            "https://nominatim.openstreetmap.org/reverse"
            f"?lat={latitude}&lon={longitude}&format=jsonv2"
            "&zoom=18&addressdetails=1&accept-language=th"
        )
        headers = {"User-Agent": "thai-news-discord-bot/1.0"}
        async with aiohttp.ClientSession(headers=headers) as session:
            async with session.get(url) as response:
                response.raise_for_status()
                data = json.loads(await response.text())

        address = data.get("address", {})
        return (
            data.get("name")
            or address.get("road")
            or address.get("suburb")
            or address.get("city")
            or "ไม่ทราบชื่อสถานที่"
        )

    @commands.hybrid_command(name="pm25", description="ดูค่าฝุ่น PM2.5 ตามพิกัด")
    async def pm25(
        self,
        ctx,
        latitude: float = 13.7563,
        longitude: float = 100.5018,
    ):
        try:
            if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
                raise ValueError("latitude ต้องอยู่ระหว่าง -90 ถึง 90 และ longitude ระหว่าง -180 ถึง 180")

            data = await self.get_data(latitude, longitude)
            location_name = await self.get_location_name(latitude, longitude)
            current = data["current"]
            pm25 = current["pm2_5"]
            aqi = current["us_aqi_pm2_5"]

            if aqi <= 50:
                level, color = "ดี", 0x2ECC71
            elif aqi <= 100:
                level, color = "ปานกลาง", 0xF1C40F
            elif aqi <= 150:
                level, color = "ไม่ดีต่อกลุ่มเสี่ยง", 0xE67E22
            elif aqi <= 200:
                level, color = "ไม่ดีต่อสุขภาพ", 0xE74C3C
            elif aqi <= 300:
                level, color = "ไม่ดีต่อสุขภาพมาก", 0x8E44AD
            else:
                level, color = "อันตราย", 0x7F0000

            embed = discord.Embed(
                title=f"ค่าฝุ่น PM2.5 - {location_name}",
                description=(
                    f"ข้อมูล ณ วันที่ **{current['time'].replace('T', ' ')} น.**\n"
                    "ข้อมูลจาก [Open-Meteo](https://open-meteo.com/) "
                    "และ CAMS (ค่าประมาณจากแบบจำลอง)\n"
                    "ชื่อสถานที่จาก [OpenStreetMap](https://www.openstreetmap.org/)"
                ),
                color=color,
            )
            embed.add_field(name="🌫️ PM2.5", value=f"**{pm25:.1f} µg/m³**", inline=True)
            embed.add_field(name="📊 US AQI (PM2.5)", value=f"**{aqi}**", inline=True)
            embed.add_field(name="สถานะคุณภาพอากาศ", value=f"**{level}**", inline=False)
            embed.set_footer(
                text=(
                    f"พิกัดที่ร้องขอ: {latitude:.4f}, {longitude:.4f}"
                )
            )
            await ctx.send(embed=embed)
        except Exception as error:
            await ctx.send(
                embed=discord.Embed(
                    title="❌ ไม่สามารถโหลดข้อมูล PM2.5 ได้",
                    description=str(error),
                    color=0xFF0000,
                )
            )


async def setup(bot):
    await bot.add_cog(PM25(bot))
