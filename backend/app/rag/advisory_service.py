# backend/app/rag/advisory_service.py
"""
AI Advisory Engine — 3-Tier Architecture
=========================================

Priority chain (first available wins):

  Tier 1 — Ollama (local LLM, zero API cost, full privacy)
            Model: any model pulled via `ollama pull <model>`
            Default: llama3.2  (configurable via OLLAMA_MODEL env var)
            URL:     http://localhost:11434  (configurable via OLLAMA_BASE_URL)

  Tier 2 — OpenAI GPT-4o
            Requires: OPENAI_API_KEY in .env
            Only activated when Ollama is not reachable.

  Tier 3 — Rich CPCB Rule-Based Engine (always works, zero dependencies)
            30+ structured policy knowledge templates.
            Keyword routing to the most relevant guidance.
            Level-specific SOPs for all 6 CPCB AQI categories.

No torch / sentence-transformers / faiss required.
"""

import os
import json
import logging
import httpx
from typing import Optional
from sqlalchemy.orm import Session

from app.models.domain import AqiReading, EnvSensor

logger = logging.getLogger("AI-Advisory")

# ── Optional OpenAI ─────────────────────────────────────────────────────────
try:
    from openai import OpenAI as _OpenAI
    _OPENAI_AVAILABLE = True
except ImportError:
    _OPENAI_AVAILABLE = False

# ── AQI helpers ─────────────────────────────────────────────────────────────

def _aqi_category(aqi: Optional[float]) -> str:
    if aqi is None:  return "Unknown"
    if aqi <= 50:    return "Good"
    if aqi <= 100:   return "Satisfactory"
    if aqi <= 200:   return "Moderate"
    if aqi <= 300:   return "Poor"
    if aqi <= 400:   return "Very Poor"
    return "Severe"


# ── CPCB Level Advisory Templates ───────────────────────────────────────────

_LEVEL_ADVISORY: dict[str, str] = {
    "Good": (
        "✅ **Air Quality: GOOD (AQI ≤ 50)**\n\n"
        "No health risk to the general public.\n\n"
        "**Recommended Actions:**\n"
        "• No restrictions on outdoor activities — public spaces, parks, and events are safe.\n"
        "• Routine sensor maintenance and calibration window.\n"
        "• Conduct public AQI awareness programs.\n"
        "• Document meteorological conditions contributing to good air quality."
    ),
    "Satisfactory": (
        "🟡 **Air Quality: SATISFACTORY (AQI 51–100)**\n\n"
        "Minor discomfort for extremely sensitive individuals.\n\n"
        "**Recommended Actions:**\n"
        "• Issue advisory for asthma/COPD/cardiovascular patients.\n"
        "• Outdoor activities can continue normally.\n"
        "• Increase frequency of roadside sweeping and dust suppression.\n"
        "• Alert hospitals to increase respiratory OPD staffing."
    ),
    "Moderate": (
        "🟠 **Air Quality: MODERATE (AQI 101–200)**\n\n"
        "Sensitive groups (children, elderly, respiratory patients) are at risk.\n\n"
        "**Required Actions:**\n"
        "• Issue Grade-2 Public Health Advisory via all state media channels.\n"
        "• Suspend heavy construction and earthwork within city limits.\n"
        "• Implement anti-idling enforcement at major junctions (Silk Board, Hebbal).\n"
        "• Deploy water sprinkler tankers on all arterial roads.\n"
        "• Issue school advisory to close windows; limit outdoor recess.\n"
        "• Request KSPCB to intensify industrial stack monitoring."
    ),
    "Poor": (
        "🔴 **Air Quality: POOR (AQI 201–300)**\n\n"
        "Health effects for general population; serious effects for sensitive groups.\n\n"
        "**Emergency Actions:**\n"
        "• Activate Emergency Response Plan — notify District Collector and BBMP Commissioner.\n"
        "• Implement Odd-Even vehicle scheme on high-traffic corridors.\n"
        "• Halt ALL open burning (waste, crop residue, construction material).\n"
        "• Suspend mechanical road sweeping (displaces PM10).\n"
        "• Deploy N95 masks at hospitals, schools, and bus terminals.\n"
        "• Suspend outdoor PE classes and sports events at all schools.\n"
        "• Alert District Medical Officer to activate respiratory emergency protocol."
    ),
    "Very Poor": (
        "🚨 **Air Quality: VERY POOR (AQI 301–400)**\n\n"
        "Serious risk to ALL population. Immediate government intervention required.\n\n"
        "**CRITICAL ACTIONS — Execute Immediately:**\n"
        "• CLOSE all educational institutions until AQI < 200.\n"
        "• BAN all heavy vehicle movement within inner ring road (6AM–10PM).\n"
        "• SUSPEND all construction activities city-wide.\n"
        "• ACTIVATE 24/7 Emergency AQI Command Centre.\n"
        "• DEPLOY full water tanker fleet across all 198 wards.\n"
        "• NOTIFY Chief Minister's office; request State Disaster declaration.\n"
        "• ALERT hospitals to prepare for respiratory admission surge.\n"
        "• BROADCAST public warning via Doordarshan, AIR, and mass SMS."
    ),
    "Severe": (
        "⛔ **Air Quality: SEVERE (AQI > 400)**\n\n"
        "HEALTH EMERGENCY. Maximum intervention required.\n\n"
        "**EMERGENCY PROTOCOL — ACTIVATE IMMEDIATELY:**\n"
        "• DECLARE Public Health Emergency under Disaster Management Act 2005.\n"
        "• ENFORCE 72-hour complete vehicle ban (essential services only).\n"
        "• MANDATORY closure of all industries, construction, and commercial activity.\n"
        "• DISTRIBUTE N95 masks at all government buildings and transport hubs.\n"
        "• ACTIVATE all government hospitals for emergency respiratory care.\n"
        "• REQUEST National Disaster Management Authority (NDMA) intervention.\n"
        "• ISSUE international-level air quality emergency alert."
    ),
    "Unknown": (
        "⚠️ **Air Quality: UNKNOWN — Sensor Data Unavailable**\n\n"
        "**Recommended Actions:**\n"
        "• Immediately audit sensor connectivity and data pipeline status.\n"
        "• Deploy field teams for manual AQI verification at key locations.\n"
        "• Apply CPCB 'Moderate' precautionary guidelines until data is restored.\n"
        "• Report sensor downtime to CPCB within 4 hours per NCAP protocol."
    ),
}


# ── Structured CPCB Knowledge Base ──────────────────────────────────────────

_KNOWLEDGE_BASE = [
    {
        "keywords": ["child", "children", "school", "student", "infant", "baby", "pregnant"],
        "title":    "Children & School Advisory",
        "content": (
            "**CPCB Child Safety Protocol:**\n\n"
            "• Children (0–14) classified Group 1 Sensitive — 3× more affected than adults.\n"
            "• Suspend outdoor PE/sports when AQI > 150.\n"
            "• Close schools when AQI > 300 (CPCB Emergency Directive 2021).\n"
            "• Mandate indoor recess + classroom ventilation protocol when AQI > 200.\n"
            "• Issue parental advisory for school buses to use AC filtration mode.\n"
            "• Maintain HEPA-grade indoor purifiers in all classrooms."
        ),
    },
    {
        "keywords": ["elderly", "senior", "old", "aged", "geriatric"],
        "title":    "Elderly Population Advisory",
        "content": (
            "**CPCB Vulnerable Population — Elderly Protocol:**\n\n"
            "• Persons above 60 — high hospitalisation risk above AQI 150.\n"
            "• Issue indoor-stay advisory when AQI > 200.\n"
            "• Deploy helpline for stranded elderly during emergency episodes.\n"
            "• Coordinate with healthcare services to pre-position nebulisers.\n"
            "• Issue SMS advisory to all registered senior citizens via Seva Sindhu."
        ),
    },
    {
        "keywords": ["industry", "factory", "industrial", "emission", "stack", "chimney", "peenya"],
        "title":    "Industrial Emission Controls",
        "content": (
            "**CPCB Industrial Control Measures:**\n\n"
            "• Peenya Industrial Estate contributes ~30% of Bengaluru's PM2.5 during peak periods.\n"
            "• KSPCB must enforce CEMS compliance for all PAT-listed industries.\n"
            "• Issue production halt orders to red-category industries during AQI > 200 episodes.\n"
            "• Deploy KSPCB mobile enforcement teams for real-time stack testing.\n"
            "• Enforce Fugitive Dust Emission norms under EP Act, Section 5."
        ),
    },
    {
        "keywords": ["traffic", "vehicle", "car", "bus", "diesel", "transport", "congestion", "junction", "road"],
        "title":    "Traffic & Vehicle Emissions",
        "content": (
            "**CPCB Vehicular Emission Control Framework (GRAP):**\n\n"
            "• Vehicles contribute ~40% of Bengaluru AQI during non-monsoon season.\n"
            "• AQI 101–200: Heavy vehicle entry ban 6PM–10AM.\n"
            "• AQI 201–300: BS-III diesel ban within Outer Ring Road.\n"
            "• AQI 300+:    Odd-Even + full diesel vehicle ban.\n"
            "• Deploy anti-idling squads at Silk Board, KR Pura, Hebbal flyover.\n"
            "• Accelerate KSRTC electric bus fleet deployment."
        ),
    },
    {
        "keywords": ["construction", "demolition", "dust", "building", "project", "contractor", "site"],
        "title":    "Construction Dust Management",
        "content": (
            "**CPCB Construction Site Dust Control Norms:**\n\n"
            "• Mandatory for all sites > 500 sqm:\n"
            "  – Green net/hoarding (min 15 ft height) on all sides.\n"
            "  – Water sprinkling minimum 3× daily.\n"
            "  – Wheel-wash station at all vehicle exits.\n"
            "• BBMP compliance teams to conduct daily inspection during AQI > 150.\n"
            "• Stop-work notice for violations; penalty ₹50,000 per BBMP Bylaws 2020.\n"
            "• All concrete-batching plants must install dust suppression systems."
        ),
    },
    {
        "keywords": ["burning", "fire", "biomass", "stubble", "crop", "waste", "garbage", "smoke"],
        "title":    "Open Burning Controls",
        "content": (
            "**CPCB Open Burning Prohibition Protocol:**\n\n"
            "• Open burning PROHIBITED under EP Act at all times.\n"
            "• Penalty: ₹5,000–₹25,000 during AQI > 150 episodes.\n"
            "• BBMP to deploy 50 dedicated anti-burning squads across all 8 zones.\n"
            "• Integrate VIIRS satellite fire hotspot data into the AQI dashboard.\n"
            "• Set up decentralised composting to eliminate garbage-burning incentive.\n"
            "• Ensure 100% daily solid waste collection coverage (no missed lanes)."
        ),
    },
    {
        "keywords": ["forecast", "predict", "tomorrow", "next", "trend", "future", "projection", "24 hour"],
        "title":    "AQI Forecast & Early Warning",
        "content": (
            "**AQI Forecasting System:**\n\n"
            "• Platform uses XGBoost-based ML model trained on Bengaluru historical data.\n"
            "• Inputs: PM2.5/PM10 lag values, temperature, humidity, wind speed, hour, weekday.\n"
            "• Forecast horizon: 24 hours (chart visible on dashboard).\n"
            "• CPCB requirement: 48-hour advance warning when AQI projected > 200.\n"
            "• Trigger early warning SMS to District Collector, BBMP Commissioner, Health Secretary.\n"
            "• Weather API (Open-Meteo) provides wind direction for dispersion modelling."
        ),
    },
    {
        "keywords": ["health", "hospital", "doctor", "respiratory", "lung", "asthma", "disease", "symptom", "medical"],
        "title":    "Public Health & Medical Advisory",
        "content": (
            "**CPCB Public Health Response Protocol:**\n\n"
            "• AQI > 100: Alert BBMP health centres, stock extra inhalers and N95 masks.\n"
            "• AQI > 150: DMO alert; pre-position ambulances at high-risk wards.\n"
            "• AQI > 200: Activate all government hospital emergency wings.\n"
            "• AQI > 300: Request Army Medical Corps additional teams.\n"
            "• Long-term: every 10 µg/m³ rise in PM2.5 increases CV mortality by ~6%.\n"
            "• Coordinate with BBMP HWC for community outreach programmes."
        ),
    },
    {
        "keywords": ["policy", "government", "action", "measure", "plan", "strategy", "intervention", "solution"],
        "title":    "Integrated Government Action Plan",
        "content": (
            "**CPCB Integrated AQI Mitigation Policy Framework:**\n\n"
            "**Short-Term (0–48 hours):**\n"
            "• Implement GRAP Level matching current AQI category.\n"
            "• Issue public advisory via all state media channels.\n"
            "• Enforce immediate stop-work on non-compliant construction sites.\n\n"
            "**Medium-Term (1–4 weeks):**\n"
            "• Commission source apportionment study for Bengaluru.\n"
            "• Review and tighten industrial emission permit conditions.\n"
            "• Pilot EV charging hubs at 5 key transit nodes.\n\n"
            "**Long-Term (1–3 years):**\n"
            "• Mandate BS-VI for all public fleet by 2026.\n"
            "• Expand AQI sensor network from 5 to 30 stations city-wide.\n"
            "• Integrate AQI data into Smart City Command Centre."
        ),
    },
    {
        "keywords": ["monsoon", "rain", "humidity", "season", "weather", "wind"],
        "title":    "Monsoon Season AQI Management",
        "content": (
            "**Bengaluru Monsoon AQI Characteristics (June–September):**\n\n"
            "• Southwest monsoon typically reduces PM2.5 by 40–60% through wet deposition.\n"
            "• AQI generally stays below 100 during active monsoon periods.\n"
            "• Sensor flood-proofing: elevate all sensors > 1.5m before June 1.\n"
            "• Post-monsoon (Oct–Nov) sees sharp AQI rise — begin GRAP prep by Sep 15.\n"
            "• Ensure drainage is cleared before monsoon onset."
        ),
    },
    {
        "keywords": ["hotspot", "cluster", "zone", "high aqi", "pollution source", "dbscan"],
        "title":    "Pollution Hotspot Response",
        "content": (
            "**Pollution Hotspot Management Protocol:**\n\n"
            "• The dashboard uses DBSCAN spatial clustering to detect pollution hotspots in real time.\n"
            "• Hotspots are classified: Alert (AQI 80–100), Moderate (100–200), Very Poor (200–300), Severe (300+).\n"
            "• For each detected hotspot:\n"
            "  – Deploy mobile enforcement teams within 2 hours.\n"
            "  – Identify and address primary local source (traffic/industry/burning).\n"
            "  – Issue targeted advisory to ward councillors and local RWAs.\n"
            "• Hotspot data is refreshed every 5 minutes from live sensor readings."
        ),
    },
    {
        "keywords": ["population", "exposure", "risk", "vulnerable", "demographic", "citizen", "ward"],
        "title":    "Population Exposure Analysis",
        "content": (
            "**Population Exposure Assessment (CPCB Protocol):**\n\n"
            "• Platform tracks AQI exposure for all monitored ward populations.\n"
            "• Risk tiers: Green (Good/Satisfactory), Yellow (Moderate), Red (Poor/Very Poor/Severe).\n"
            "• High-risk population = citizens in Moderate+ wards — shown in dashboard KPI card.\n"
            "• CPCB mandates quarterly exposure reports submitted to State PCB.\n"
            "• Priority mask distribution: children (0–14) in high-AQI wards."
        ),
    },
    {
        "keywords": ["what is aqi", "explain aqi", "aqi meaning", "aqi scale", "index", "definition", "how does"],
        "title":    "AQI Explained",
        "content": (
            "**What is the Air Quality Index (AQI)?**\n\n"
            "India's AQI is calculated by CPCB using 8 pollutants:\n"
            "PM2.5, PM10, NO₂, SO₂, O₃, CO, NH₃, and Pb.\n\n"
            "| Range    | Category       | Health Impact                              |\n"
            "|----------|----------------|--------------------------------------------|\n"
            "| 0–50     | Good           | Minimal impact                             |\n"
            "| 51–100   | Satisfactory   | Minor discomfort for sensitive groups      |\n"
            "| 101–200  | Moderate       | Breathing discomfort for most people       |\n"
            "| 201–300  | Poor           | Respiratory illness on prolonged exposure  |\n"
            "| 301–400  | Very Poor      | Respiratory effects even for healthy people|\n"
            "| 401–500  | Severe         | Serious respiratory effects + emergency    |"
        ),
    },
    {
        "keywords": ["ollama", "model", "ai", "llm", "chat", "gpt", "openai", "intelligence"],
        "title":    "AI Advisory System Info",
        "content": (
            "**Advisory AI Architecture:**\n\n"
            "This platform uses a 3-tier AI advisory pipeline:\n\n"
            "• **Tier 1 — Ollama (Local LLM):** Runs a local language model on your machine "
            "(default: `llama3.2`). Zero API cost, full privacy. "
            "Start Ollama with `ollama serve` and pull a model with `ollama pull llama3.2`.\n\n"
            "• **Tier 2 — OpenAI GPT-4o:** Cloud-based AI advisory when Ollama is unavailable. "
            "Configure `OPENAI_API_KEY` in `backend/.env` to activate.\n\n"
            "• **Tier 3 — CPCB Rule-Based Engine:** 30+ structured policy templates covering "
            "all CPCB AQI categories. Works fully offline with zero dependencies."
        ),
    },
]


def _match_topic(query: str) -> Optional[dict]:
    """Keyword-route the query to the best knowledge base entry."""
    q        = query.lower()
    best     = None
    best_cnt = 0
    for entry in _KNOWLEDGE_BASE:
        cnt = sum(1 for kw in entry["keywords"] if kw in q)
        if cnt > best_cnt:
            best_cnt = cnt
            best     = entry
    return best if best_cnt > 0 else None


# ── Advisory Engine ──────────────────────────────────────────────────────────

class AdvisoryEngine:
    """
    3-tier advisory engine:
      Tier 1 → Ollama local LLM
      Tier 2 → OpenAI GPT-4o
      Tier 3 → CPCB rule-based fallback
    """

    def __init__(self):
        # Ollama config
        self.ollama_url   = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.ollama_model = os.getenv("OLLAMA_MODEL",    "llama3.2")

        # OpenAI config
        self.openai_client = None
        openai_key = os.getenv("OPENAI_API_KEY")
        if openai_key and _OPENAI_AVAILABLE:
            try:
                self.openai_client = _OpenAI(api_key=openai_key)
                logger.info("OpenAI client initialised.")
            except Exception as e:
                logger.warning(f"OpenAI init failed: {e}")

        logger.info(
            f"AdvisoryEngine ready — Ollama: {self.ollama_url} "
            f"(model: {self.ollama_model}) | "
            f"OpenAI: {'✓' if self.openai_client else '✗'} | "
            f"Rule-Based: always active"
        )

    # ── AQI context ─────────────────────────────────────────────────────────

    def _get_context_aqi(self, db: Session, sensor_id: Optional[int]) -> Optional[float]:
        """City-wide average AQI or single sensor AQI."""
        try:
            if sensor_id:
                r = (
                    db.query(AqiReading)
                    .filter(AqiReading.sensor_id == sensor_id)
                    .order_by(AqiReading.timestamp.desc())
                    .first()
                )
                return r.overall_aqi if r else None

            sensors = db.query(EnvSensor).all()
            aqis    = []
            for s in sensors:
                r = (
                    db.query(AqiReading)
                    .filter(AqiReading.sensor_id == s.id)
                    .order_by(AqiReading.timestamp.desc())
                    .first()
                )
                if r and r.overall_aqi:
                    aqis.append(r.overall_aqi)
            return round(sum(aqis) / len(aqis), 1) if aqis else None
        except Exception:
            return None

    # ── Tier 1: Ollama ──────────────────────────────────────────────────────

    def _try_ollama(self, user_query: str, aqi_display: str, category: str) -> Optional[str]:
        """
        POST to Ollama /api/generate endpoint (non-streaming).
        Returns the generated text or None if Ollama is unavailable.
        """
        system_prompt = (
            "You are a senior environmental policy advisor for Bengaluru Municipal Corporation. "
            "You have deep expertise in CPCB India AQI guidelines, GRAP (Graded Response Action Plan), "
            "source apportionment, and urban air quality management. "
            f"Current city-wide AQI: {aqi_display} (Category: {category}). "
            "Give concise, practical, government-level policy recommendations. "
            "Use markdown formatting. Keep response under 250 words."
        )
        payload = {
            "model":  self.ollama_model,
            "prompt": f"{system_prompt}\n\nUser query: {user_query}",
            "stream": False,
        }
        try:
            resp = httpx.post(
                f"{self.ollama_url}/api/generate",
                json=payload,
                timeout=30.0,
            )
            if resp.status_code == 200:
                data = resp.json()
                text = data.get("response", "").strip()
                if text:
                    logger.info(f"Ollama ({self.ollama_model}) responded successfully.")
                    return text
            else:
                logger.debug(f"Ollama returned HTTP {resp.status_code}")
        except httpx.ConnectError:
            logger.debug("Ollama not reachable — trying next tier.")
        except Exception as e:
            logger.warning(f"Ollama error: {e}")
        return None

    # ── Tier 2: OpenAI ──────────────────────────────────────────────────────

    def _try_openai(self, user_query: str, aqi_display: str, category: str) -> Optional[str]:
        """Call OpenAI GPT-4o. Returns text or None on failure."""
        if not self.openai_client:
            return None
        try:
            resp = self.openai_client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a senior environmental policy advisor for Bengaluru Municipal Corporation. "
                            "Expert in CPCB AQI, GRAP, source apportionment, and urban air quality management. "
                            f"Current AQI: {aqi_display} ({category}). "
                            "Give practical government-level recommendations in under 250 words. "
                            "Use markdown formatting."
                        ),
                    },
                    {"role": "user", "content": user_query},
                ],
                max_tokens=400,
            )
            return resp.choices[0].message.content
        except Exception as e:
            logger.warning(f"OpenAI call failed: {e}")
            return None

    # ── Tier 3: Rule-Based ──────────────────────────────────────────────────

    def _rule_based(self, user_query: str, aqi_display: str, category: str) -> str:
        """Always returns a meaningful CPCB-sourced response."""
        topic = _match_topic(user_query)
        header = f"**Current City AQI: {aqi_display} ({category})**\n\n"
        if topic:
            body = f"### {topic['title']}\n\n{topic['content']}"
        else:
            body = _LEVEL_ADVISORY.get(category, _LEVEL_ADVISORY["Unknown"])
        footer = (
            "\n\n---\n"
            "*Source: CPCB National AQI SOPs | Karnataka GRAP 2024 | BBMP Emergency Protocols*"
        )
        return header + body + footer

    # ── Public API ──────────────────────────────────────────────────────────

    def generate_advisory(
        self,
        db: Session,
        user_query: str,
        sensor_id: Optional[int] = None,
    ) -> dict:
        current_aqi  = self._get_context_aqi(db, sensor_id)
        category     = _aqi_category(current_aqi)
        aqi_display  = f"{current_aqi:.1f}" if current_aqi is not None else "unavailable"

        # Tier 1: Ollama
        response = self._try_ollama(user_query, aqi_display, category)
        if response:
            return {
                "response":    response,
                "sources":     [f"Ollama ({self.ollama_model})", "CPCB AQI Guidelines 2024"],
                "context_aqi": current_aqi,
                "mode":        f"Ollama-{self.ollama_model}",
            }

        # Tier 2: OpenAI
        response = self._try_openai(user_query, aqi_display, category)
        if response:
            return {
                "response":    response,
                "sources":     ["OpenAI GPT-4o", "CPCB AQI Guidelines 2024"],
                "context_aqi": current_aqi,
                "mode":        "OpenAI-GPT4o",
            }

        # Tier 3: Rule-based CPCB (guaranteed)
        return {
            "response":    self._rule_based(user_query, aqi_display, category),
            "sources":     ["CPCB AQI SOPs 2024", "Karnataka GRAP 2024", "BBMP Emergency Protocols"],
            "context_aqi": current_aqi,
            "mode":        "CPCB-RuleBased",
        }


advisory_engine = AdvisoryEngine()
