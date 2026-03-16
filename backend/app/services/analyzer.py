"""
AI Website Analyzer
Uses Claude (or OpenAI) to analyze business websites and score them as leads.
"""
import httpx
import json
from typing import Dict, Any, Optional
from bs4 import BeautifulSoup
from app.core.config import settings


ANALYSIS_PROMPT = """You are an expert web developer and digital marketing consultant analyzing a business website to determine if they need web development services.

Business: {business_name}
Business Type: {business_type}
Website URL: {website_url}

Website Content (first 3000 chars):
{content}

Analyze this website and respond with ONLY valid JSON in this exact format:
{{
  "website_score": <float 1-10, where 1=terrible/outdated, 10=excellent/modern>,
  "lead_score": <float 1-10, where 10=very likely to need services, 1=unlikely>,
  "issues": [<list of specific problems found>],
  "opportunities": [<list of specific improvements you could offer>],
  "has_booking_system": <boolean>,
  "is_mobile_friendly": <boolean>,
  "has_modern_design": <boolean>,
  "summary": "<2-sentence pitch you would use to reach out>"
}}

Scoring guide:
- Website score 1-3: Very outdated, broken, or missing key features
- Website score 4-6: Functional but needs improvements  
- Website score 7-10: Modern and well-built
- Lead score 8-10: Clear pain points, no website or terrible website
- Lead score 5-7: Could benefit from improvements
- Lead score 1-4: Website looks fine, probably not a good lead"""

NO_WEBSITE_PROMPT = """You are analyzing a business that appears to have NO website.

Business: {business_name}
Business Type: {business_type}
City: {city}

A {business_type} in {city} with no website is a strong candidate for web development services.

Respond with ONLY valid JSON:
{{
  "website_score": 0,
  "lead_score": 9.5,
  "issues": ["No website found", "Missing online presence", "Losing customers to competitors with websites"],
  "opportunities": ["Build from scratch - full project opportunity", "SEO setup", "Booking system", "Contact forms", "Google Business integration"],
  "has_booking_system": false,
  "is_mobile_friendly": false,
  "has_modern_design": false,
  "summary": "They have no website at all - perfect cold outreach opportunity for a full website build."
}}"""


class WebsiteAnalyzer:
    """Analyzes websites using AI to score lead quality."""

    async def analyze(
        self,
        business_name: str,
        business_type: str,
        website_url: Optional[str],
        city: str = "",
    ) -> Dict[str, Any]:
        """Main analysis entry point."""
        if not website_url:
            return await self._analyze_no_website(business_name, business_type, city)

        # Fetch website content
        content = await self._fetch_website_content(website_url)

        if not content:
            return await self._analyze_no_website(business_name, business_type, city)

        # Try AI analysis, fall back to rule-based
        try:
            return await self._ai_analyze(
                business_name, business_type, website_url, content
            )
        except Exception:
            return self._rule_based_analyze(business_name, business_type, website_url, content)

    def _rule_based_analyze(
        self,
        business_name: str,
        business_type: str,
        website_url: str,
        content: str,
    ) -> Dict[str, Any]:
        """Rule-based website scoring when AI is unavailable."""
        import re
        content_lower = content.lower()
        issues = []
        opportunities = []
        website_score = 5.0
        lead_score = 6.0

        # Check for common quality indicators
        has_ssl = website_url.startswith("https")
        content_length = len(content)
        has_contact = any(w in content_lower for w in ["contact us", "get in touch", "reach out"])
        has_phone = bool(re.search(r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', content))
        has_email_on_page = bool(re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', content))
        has_booking = any(w in content_lower for w in ["book now", "schedule", "appointment", "reserve", "booking"])
        has_social = any(w in content_lower for w in ["facebook", "instagram", "twitter", "linkedin", "youtube"])
        has_responsive = any(w in content_lower for w in ["viewport", "responsive", "mobile"])
        has_modern_words = any(w in content_lower for w in ["tailwind", "react", "next", "modern"])

        # Short content = thin or poorly built site
        if content_length < 500:
            issues.append("Very thin website content")
            website_score -= 2.0
            lead_score += 1.5
        elif content_length < 1500:
            issues.append("Limited website content")
            website_score -= 1.0
            lead_score += 0.5

        if not has_ssl:
            issues.append("No SSL/HTTPS - security risk")
            website_score -= 1.5
            lead_score += 1.0

        if not has_contact:
            issues.append("No clear contact section")
            website_score -= 0.5
            lead_score += 0.5
            opportunities.append("Add proper contact page")

        if not has_booking:
            issues.append("No online booking system")
            opportunities.append("Add online booking/scheduling")
            lead_score += 0.5
        else:
            website_score += 1.0

        if not has_social:
            issues.append("No social media links")
            opportunities.append("Social media integration")

        if has_phone:
            website_score += 0.5
        if has_email_on_page:
            website_score += 0.5

        opportunities.append("SEO optimization")
        opportunities.append("Performance improvements")

        # Clamp scores
        website_score = max(1.0, min(10.0, website_score))
        lead_score = max(1.0, min(10.0, lead_score))

        return {
            "has_website": True,
            "website_score": round(website_score, 1),
            "lead_score": round(lead_score, 1),
            "issues": issues if issues else ["Basic website present"],
            "opportunities": opportunities,
            "has_booking_system": has_booking,
            "is_mobile_friendly": has_responsive,
            "has_modern_design": has_modern_words,
            "summary": f"{business_name} has a website that could benefit from improvements.",
        }

    async def _fetch_website_content(self, url: str) -> Optional[str]:
        """Fetch and clean website HTML."""
        try:
            async with httpx.AsyncClient(
                timeout=15,
                follow_redirects=True,
                headers={
                    "User-Agent": "Mozilla/5.0 (compatible; LeadForgeBot/1.0)"
                },
            ) as client:
                resp = await client.get(url)
                soup = BeautifulSoup(resp.text, "lxml")

                # Remove scripts and styles
                for tag in soup(["script", "style", "nav", "footer", "noscript"]):
                    tag.decompose()

                text = soup.get_text(separator=" ", strip=True)
                # Collapse whitespace
                import re
                text = re.sub(r'\s+', ' ', text)
                return text[:3000]
        except Exception as e:
            print(f"Website fetch error for {url}: {e}")
            return None

    async def _ai_analyze(
        self,
        business_name: str,
        business_type: str,
        website_url: str,
        content: str,
    ) -> Dict[str, Any]:
        """Send to AI for analysis."""
        prompt = ANALYSIS_PROMPT.format(
            business_name=business_name,
            business_type=business_type,
            website_url=website_url,
            content=content,
        )

        response_text = await self._call_ai(prompt)

        try:
            # Extract JSON from response
            import re
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                result["has_website"] = True
                result["raw_content_length"] = len(content)
                return result
        except (json.JSONDecodeError, AttributeError):
            pass

        # Fallback scoring
        return {
            "has_website": True,
            "website_score": 5.0,
            "lead_score": 5.0,
            "issues": ["Could not analyze website"],
            "opportunities": ["Manual review recommended"],
            "has_booking_system": False,
            "is_mobile_friendly": True,
            "has_modern_design": True,
            "summary": "Website exists but analysis failed - manual review recommended.",
        }

    async def _analyze_no_website(
        self, business_name: str, business_type: str, city: str
    ) -> Dict[str, Any]:
        """Score a business with no website."""
        try:
            prompt = NO_WEBSITE_PROMPT.format(
                business_name=business_name,
                business_type=business_type,
                city=city,
            )
            response_text = await self._call_ai(prompt)
            import re
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                result["has_website"] = False
                return result
        except Exception:
            pass

        return {
            "has_website": False,
            "website_score": 0,
            "lead_score": 9.0,
            "issues": ["No website found", "Missing online presence", "Losing customers to competitors with websites"],
            "opportunities": ["Full website build", "SEO setup", "Booking system", "Google Business integration"],
            "has_booking_system": False,
            "is_mobile_friendly": False,
            "has_modern_design": False,
            "summary": f"{business_name} has no website — strong outreach opportunity for a full build.",
        }

    async def _call_ai(self, prompt: str) -> str:
        """Call AI provider."""
        try:
            if settings.AI_PROVIDER == "groq" and settings.GROQ_API_KEY:
                return await self._call_groq(prompt)
            elif settings.AI_PROVIDER == "gemini" and settings.GEMINI_API_KEY:
                return await self._call_gemini(prompt)
            elif settings.AI_PROVIDER == "anthropic" and settings.ANTHROPIC_API_KEY:
                return await self._call_anthropic(prompt)
            elif settings.OPENAI_API_KEY:
                return await self._call_openai(prompt)
        except Exception as e:
            print(f"AI call failed (will use rule-based scoring): {e}")
        raise ValueError("AI unavailable")

    async def _call_groq(self, prompt: str) -> str:
        from groq import AsyncGroq
        client = AsyncGroq(api_key=settings.GROQ_API_KEY)
        response = await client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1024,
            temperature=0.3,
        )
        return response.choices[0].message.content

    async def _call_gemini(self, prompt: str) -> str:
        from google import genai
        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt,
        )
        return response.text

    async def _call_anthropic(self, prompt: str) -> str:
        import anthropic
        client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
        message = await client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text

    async def _call_openai(self, prompt: str) -> str:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1024,
        )
        return response.choices[0].message.content


class EmailPersonalizer:
    """Generates personalized email content using AI."""

    async def personalize(
        self,
        template_subject: str,
        template_body: str,
        lead_data: Dict[str, Any],
        analysis: Dict[str, Any],
        sender_name: str,
    ) -> Dict[str, str]:
        """Personalize email template for a specific lead."""
        # Basic variable substitution first
        subject = template_subject.replace("{{business_name}}", lead_data.get("business_name", ""))
        body = template_body.replace("{{business_name}}", lead_data.get("business_name", ""))
        body = body.replace("{{sender_name}}", sender_name)

        # AI enhancement if we have analysis data
        issues = analysis.get("issues", [])
        opportunities = analysis.get("opportunities", [])

        if issues or opportunities:
            body = await self._ai_enhance_email(
                body, lead_data, issues, opportunities, sender_name
            )

        return {"subject": subject, "body": body}

    async def _ai_enhance_email(
        self,
        base_body: str,
        lead_data: Dict,
        issues: list,
        opportunities: list,
        sender_name: str,
    ) -> str:
        """Use AI to make email more specific and compelling."""
        prompt = f"""You are a sales copywriter. Make this email MORE SPECIFIC and compelling by weaving in the specific issues found.

Business: {lead_data.get('business_name')}
Business Type: {lead_data.get('business_type')}
Issues found: {', '.join(issues[:3])}
Opportunities: {', '.join(opportunities[:2])}

Base email:
{base_body}

Rules:
- Keep it SHORT (under 100 words for the body)
- Mention 1-2 specific issues naturally
- Sound human, not salesy
- Do not change the greeting or sign-off structure
- Return ONLY the improved email body, no explanations"""

        try:
            enhanced = await self._call_ai(prompt)
            return enhanced.strip()
        except Exception:
            return base_body

    async def _call_ai(self, prompt: str) -> str:
        try:
            if settings.AI_PROVIDER == "groq" and settings.GROQ_API_KEY:
                from groq import AsyncGroq
                client = AsyncGroq(api_key=settings.GROQ_API_KEY)
                response = await client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=512,
                    temperature=0.3,
                )
                return response.choices[0].message.content
            elif settings.AI_PROVIDER == "gemini" and settings.GEMINI_API_KEY:
                from google import genai
                client = genai.Client(api_key=settings.GEMINI_API_KEY)
                response = client.models.generate_content(
                    model="gemini-2.0-flash",
                    contents=prompt,
                )
                return response.text
            elif settings.AI_PROVIDER == "anthropic" and settings.ANTHROPIC_API_KEY:
                import anthropic
                client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
                message = await client.messages.create(
                    model="claude-haiku-4-5-20251001",
                    max_tokens=512,
                    messages=[{"role": "user", "content": prompt}],
                )
                return message.content[0].text
        except Exception as e:
            print(f"Email AI enhancement failed: {e}")
        return prompt  # fallback: return unchanged
