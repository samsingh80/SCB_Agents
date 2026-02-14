# Multi-Agent Implementation Guide - Privacy Guardian & Internet Research Agents

## Overview

This guide covers implementation of two new agents:

1. **Privacy Guardian Agent** - Using existing Ollama deployment on BTP
2. **Internet Research Agent** - Using Perplexity API

## Why Perplexity for Internet Search? ✅

**Perplexity is PERFECT for this use case:**

### Advantages over traditional search APIs:

1. **✅ Conversational Search** - Natural language queries (just like your users ask)
2. **✅ AI-Powered** - Returns synthesized answers, not just links
3. **✅ Citations Included** - Automatically provides sources
4. **✅ Real-time Data** - Accesses latest internet information
5. **✅ Cost-Effective** - More affordable than Google Search API
6. **✅ Easy Integration** - Simple REST API, no complex scraping
7. **✅ No Rate Limit Issues** - Generous limits compared to Google
8. **✅ Financial Data** - Good at finding market data, news, analyst reports

### Perplexity vs Alternatives:

| Feature        | Perplexity   | Google Search API | SerpAPI     | Brave Search |
| -------------- | ------------ | ----------------- | ----------- | ------------ |
| AI Synthesis   | ✅ Yes       | ❌ No             | ❌ No       | ⚠️ Limited   |
| Citations      | ✅ Auto      | ❌ Manual         | ❌ Manual   | ❌ Manual    |
| Cost           | 💰 Low       | 💰💰💰 High       | 💰💰 Medium | 💰 Low       |
| Financial News | ✅ Excellent | ⚠️ OK             | ⚠️ OK       | ⚠️ OK        |
| Setup          | ✅ Easy      | ⚠️ Complex        | ✅ Easy     | ✅ Easy      |

**Recommendation**: Start with Perplexity, optionally add Yahoo Finance for real-time stock prices

---

## Agent 1: Privacy Guardian Agent

### Architecture

```
┌─────────────────────────────────────────┐
│     Privacy Guardian Agent              │
├─────────────────────────────────────────┤
│  Flask Server (Port 8081)               │
│  ├─ /a2a/card (discovery)               │
│  ├─ /a2a/execute (capabilities)         │
│  └─ /health (health check)              │
├─────────────────────────────────────────┤
│  Capabilities:                          │
│  ├─ confidential_analysis               │
│  ├─ pii_detection                       │
│  └─ data_masking                        │
├─────────────────────────────────────────┤
│  Ollama Client                          │
│  ├─ Base URL: [YOUR_OLLAMA_URL]        │
│  ├─ Models: llama3.1:8b, llama3.1:70b  │
│  └─ Timeout: 60s                        │
└─────────────────────────────────────────┘
```

### File Structure

```
privacy-guardian-agent/
├── server.py                    # Flask server + A2A protocol
├── ollama_client.py             # Ollama API client
├── pii_detector.py              # PII detection logic
├── data_classifier.py           # Classify data sensitivity
├── agent_card.json              # A2A agent card
├── requirements.txt             # Dependencies
├── manifest.yml                 # CF deployment config
├── .env.example                 # Environment variables template
└── README.md                    # Documentation
```

### Implementation

#### 1. server.py

```python
"""
Privacy Guardian Agent - Flask Server
Secure processing of confidential data using local Ollama models on BTP
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import json
from datetime import datetime
from ollama_client import OllamaClient
from pii_detector import PIIDetector
from data_classifier import DataClassifier

app = Flask(__name__)
CORS(app)

# Initialize components
ollama_url = os.getenv('OLLAMA_URL', 'http://ollama-service:11434')
ollama_client = OllamaClient(base_url=ollama_url)
pii_detector = PIIDetector()
data_classifier = DataClassifier()

# Load agent card
with open('agent_card.json', 'r') as f:
    AGENT_CARD = json.load(f)


@app.route('/a2a/card', methods=['GET'])
def get_agent_card():
    """A2A Discovery Endpoint - Return agent card"""
    return jsonify(AGENT_CARD), 200


@app.route('/a2a/execute', methods=['POST'])
def execute_capability():
    """A2A Execution Endpoint - Execute requested capability"""
    try:
        data = request.get_json()
        capability = data.get('capability')
        parameters = data.get('parameters', {})

        if capability == 'confidential_analysis':
            result = handle_confidential_analysis(parameters)
        elif capability == 'pii_detection':
            result = handle_pii_detection(parameters)
        elif capability == 'data_masking':
            result = handle_data_masking(parameters)
        else:
            return jsonify({
                'status': 'error',
                'error': f'Unknown capability: {capability}'
            }), 400

        return jsonify({
            'status': 'success',
            'capability': capability,
            'result': result,
            'timestamp': datetime.utcnow().isoformat()
        }), 200

    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500


def handle_confidential_analysis(params):
    """Process confidential query using local Ollama"""
    query = params.get('query')
    data_classification = params.get('data_classification', 'confidential')
    model = params.get('model', 'llama3.1:8b')
    context = params.get('context', '')

    # Classify data sensitivity
    classification = data_classifier.classify(query, context)

    # Build prompt
    system_prompt = f"""You are a secure financial analysis assistant.
You are processing {classification['level']} data that must remain on BTP.
Provide accurate, professional analysis while maintaining data confidentiality.
Do not expose sensitive details in your response."""

    user_prompt = f"""Context: {context}

Query: {query}

Provide a detailed analysis."""

    # Call Ollama
    response = ollama_client.generate(
        model=model,
        system=system_prompt,
        prompt=user_prompt,
        temperature=0.3,  # Lower for factual responses
        max_tokens=1000
    )

    # Mask any PII in response (double-check)
    masked_response = pii_detector.mask_pii(response['text'])

    return {
        'analysis': masked_response,
        'model_used': model,
        'data_classification': classification['level'],
        'confidence': classification['confidence'],
        'pii_detected': response['text'] != masked_response,
        'processing_location': 'BTP_LOCAL'
    }


def handle_pii_detection(params):
    """Detect PII in text"""
    text = params.get('text', '')

    detected = pii_detector.detect(text)

    return {
        'pii_found': len(detected) > 0,
        'pii_entities': detected,
        'risk_level': pii_detector.assess_risk(detected)
    }


def handle_data_masking(params):
    """Mask sensitive data in text"""
    text = params.get('text', '')
    mask_type = params.get('mask_type', 'redact')  # redact, hash, partial

    masked = pii_detector.mask_pii(text, mask_type=mask_type)
    entities_masked = pii_detector.detect(text)

    return {
        'original_length': len(text),
        'masked_text': masked,
        'entities_masked': len(entities_masked),
        'mask_type': mask_type
    }


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    ollama_healthy = ollama_client.health_check()

    return jsonify({
        'status': 'healthy' if ollama_healthy else 'unhealthy',
        'agent': 'privacy-guardian',
        'ollama_status': 'connected' if ollama_healthy else 'disconnected',
        'timestamp': datetime.utcnow().isoformat()
    }), 200 if ollama_healthy else 503


if __name__ == '__main__':
    port = int(os.getenv('PORT', 8081))
    app.run(host='0.0.0.0', port=port, debug=False)
```

#### 2. ollama_client.py

```python
"""
Ollama Client - Interface to BTP-hosted Ollama inference service
"""

import requests
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class OllamaClient:
    """Client for Ollama API"""

    def __init__(self, base_url: str, timeout: int = 60):
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        logger.info(f"Ollama client initialized: {base_url}")

    def generate(self,
                 model: str,
                 prompt: str,
                 system: Optional[str] = None,
                 temperature: float = 0.7,
                 max_tokens: int = 1000) -> Dict[str, Any]:
        """
        Generate text using Ollama model

        Args:
            model: Model name (e.g., 'llama3.1:8b')
            prompt: User prompt
            system: System prompt (optional)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate

        Returns:
            Dict with 'text' and metadata
        """
        try:
            payload = {
                'model': model,
                'prompt': prompt,
                'stream': False,
                'options': {
                    'temperature': temperature,
                    'num_predict': max_tokens
                }
            }

            if system:
                payload['system'] = system

            response = requests.post(
                f'{self.base_url}/api/generate',
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()

            result = response.json()

            return {
                'text': result.get('response', ''),
                'model': model,
                'tokens_generated': result.get('eval_count', 0),
                'processing_time_ms': result.get('total_duration', 0) / 1_000_000
            }

        except Exception as e:
            logger.error(f"Ollama generation failed: {e}")
            raise

    def list_models(self) -> list:
        """List available models"""
        try:
            response = requests.get(
                f'{self.base_url}/api/tags',
                timeout=10
            )
            response.raise_for_status()
            return response.json().get('models', [])
        except Exception as e:
            logger.error(f"Failed to list models: {e}")
            return []

    def health_check(self) -> bool:
        """Check if Ollama service is healthy"""
        try:
            response = requests.get(
                f'{self.base_url}/api/tags',
                timeout=5
            )
            return response.status_code == 200
        except:
            return False
```

#### 3. pii_detector.py

```python
"""
PII Detector - Detect and mask personally identifiable information
"""

import re
from typing import List, Dict


class PIIDetector:
    """Detect PII in text"""

    # Patterns for common PII
    PATTERNS = {
        'email': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        'phone': r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
        'ssn': r'\b\d{3}-\d{2}-\d{4}\b',
        'credit_card': r'\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b',
        'salary': r'\$\s*\d+[,\d]*\.?\d*',
        'name': r'\b[A-Z][a-z]+ [A-Z][a-z]+\b'  # Simple name pattern
    }

    def detect(self, text: str) -> List[Dict[str, str]]:
        """Detect PII entities in text"""
        detected = []

        for entity_type, pattern in self.PATTERNS.items():
            matches = re.finditer(pattern, text)
            for match in matches:
                detected.append({
                    'type': entity_type,
                    'value': match.group(),
                    'start': match.start(),
                    'end': match.end()
                })

        return detected

    def mask_pii(self, text: str, mask_type: str = 'redact') -> str:
        """Mask PII in text"""
        masked = text

        for entity_type, pattern in self.PATTERNS.items():
            if mask_type == 'redact':
                replacement = f'[REDACTED_{entity_type.upper()}]'
            elif mask_type == 'hash':
                replacement = '***'
            elif mask_type == 'partial':
                # Keep first and last char, mask middle
                replacement = lambda m: m.group()[0] + '*' * (len(m.group())-2) + m.group()[-1] if len(m.group()) > 2 else '***'
            else:
                replacement = '[MASKED]'

            masked = re.sub(pattern, replacement, masked)

        return masked

    def assess_risk(self, pii_entities: List[Dict]) -> str:
        """Assess risk level based on PII found"""
        if not pii_entities:
            return 'LOW'

        high_risk = ['ssn', 'credit_card']
        medium_risk = ['email', 'phone', 'salary']

        for entity in pii_entities:
            if entity['type'] in high_risk:
                return 'HIGH'
            if entity['type'] in medium_risk:
                return 'MEDIUM'

        return 'LOW'
```

#### 4. data_classifier.py

```python
"""
Data Classifier - Classify data sensitivity levels
"""

from typing import Dict


class DataClassifier:
    """Classify data by sensitivity"""

    CONFIDENTIAL_KEYWORDS = [
        'salary', 'compensation', 'internal', 'employee',
        'forecast', 'projection', 'strategy', 'merger',
        'acquisition', 'confidential', 'restricted'
    ]

    PUBLIC_KEYWORDS = [
        'earnings', 'revenue', 'public', 'filing',
        'sec', 'investor', 'press release'
    ]

    def classify(self, query: str, context: str = '') -> Dict:
        """Classify data sensitivity"""
        combined_text = (query + ' ' + context).lower()

        confidential_score = sum(
            1 for kw in self.CONFIDENTIAL_KEYWORDS
            if kw in combined_text
        )

        public_score = sum(
            1 for kw in self.PUBLIC_KEYWORDS
            if kw in combined_text
        )

        if confidential_score > public_score:
            level = 'CONFIDENTIAL'
            confidence = min(0.6 + (confidential_score * 0.1), 0.95)
        elif public_score > confidential_score:
            level = 'PUBLIC'
            confidence = min(0.6 + (public_score * 0.1), 0.95)
        else:
            level = 'RESTRICTED'
            confidence = 0.5

        return {
            'level': level,
            'confidence': confidence,
            'confidential_keywords': confidential_score,
            'public_keywords': public_score
        }
```

#### 5. requirements.txt

```txt
Flask==3.0.0
Flask-CORS==4.0.0
requests==2.31.0
python-dotenv==1.0.0
```

#### 6. manifest.yml (Cloud Foundry)

```yaml
applications:
  - name: privacy-guardian-agent
    memory: 512M
    instances: 1
    buildpack: python_buildpack
    command: python server.py
    env:
      OLLAMA_URL: https://[YOUR-OLLAMA-SERVICE].cfapps.sap.hana.ondemand.com
      PORT: 8080
    services:
      - earningsai-xsuaa
```

---

## Agent 2: Internet Research Agent (with Perplexity)

### Architecture

```
┌─────────────────────────────────────────┐
│     Internet Research Agent             │
├─────────────────────────────────────────┤
│  Flask Server (Port 8082)               │
│  ├─ /a2a/card (discovery)               │
│  ├─ /a2a/execute (capabilities)         │
│  └─ /health (health check)              │
├─────────────────────────────────────────┤
│  Capabilities:                          │
│  ├─ web_search (Perplexity)             │
│  ├─ market_data (Yahoo Finance)         │
│  └─ news_aggregation (Perplexity)       │
├─────────────────────────────────────────┤
│  API Clients:                           │
│  ├─ Perplexity API                      │
│  └─ Yahoo Finance (yfinance)            │
└─────────────────────────────────────────┘
```

### Perplexity API Integration

```python
"""
Perplexity Client - AI-powered internet search
"""

import requests
import os
from typing import Dict, Any, List


class PerplexityClient:
    """Client for Perplexity API"""

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = 'https://api.perplexity.ai'
        self.headers = {
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json'
        }

    def search(self,
               query: str,
               model: str = 'llama-3.1-sonar-large-128k-online',
               max_tokens: int = 1000) -> Dict[str, Any]:
        """
        Search using Perplexity AI

        Args:
            query: Search query
            model: Model to use (online models access real-time internet)
            max_tokens: Maximum response length

        Returns:
            Dict with answer and citations
        """
        try:
            payload = {
                'model': model,
                'messages': [
                    {
                        'role': 'system',
                        'content': 'You are a financial research assistant. Provide accurate, '
                                   'well-cited information with sources. Focus on recent data.'
                    },
                    {
                        'role': 'user',
                        'content': query
                    }
                ],
                'max_tokens': max_tokens,
                'temperature': 0.2,  # Lower for factual responses
                'return_citations': True,
                'return_images': False
            }

            response = requests.post(
                f'{self.base_url}/chat/completions',
                headers=self.headers,
                json=payload,
                timeout=30
            )
            response.raise_for_status()

            result = response.json()
            choice = result['choices'][0]

            return {
                'answer': choice['message']['content'],
                'citations': choice.get('citations', []),
                'model': model,
                'tokens_used': result['usage']['total_tokens']
            }

        except Exception as e:
            raise Exception(f'Perplexity search failed: {str(e)}')

    def get_news(self, topic: str, days: int = 7) -> Dict[str, Any]:
        """Get recent news about a topic"""
        query = f"What are the latest news articles about {topic} in the last {days} days? Include dates and sources."
        return self.search(query)

    def get_company_info(self, company: str) -> Dict[str, Any]:
        """Get company information"""
        query = f"Provide recent information about {company} including: stock performance, recent news, analyst ratings, and key financials."
        return self.search(query)
```

### Perplexity API Models

**Recommended for your use case:**

- **`llama-3.1-sonar-large-128k-online`** (Best for financial search)

  - Real-time internet access
  - 128k context window
  - Returns citations automatically
  - Cost: ~$1 per million tokens

- **`llama-3.1-sonar-small-128k-online`** (Faster, cheaper alternative)
  - Real-time internet access
  - Good for simple queries
  - Cost: ~$0.20 per million tokens

### Complete server.py for Internet Research Agent

```python
"""
Internet Research Agent - Flask Server
Real-time market intelligence using Perplexity AI
"""

from flask import Flask, request, jsonify
import os
import json
from perplexity_client import PerplexityClient
import yfinance as yf

app = Flask(__name__)

# Initialize Perplexity
perplexity_key = os.getenv('PERPLEXITY_API_KEY')
perplexity = PerplexityClient(api_key=perplexity_key)


@app.route('/a2a/execute', methods=['POST'])
def execute_capability():
    """A2A Execution Endpoint"""
    try:
        data = request.get_json()
        capability = data.get('capability')
        parameters = data.get('parameters', {})

        if capability == 'web_search':
            result = handle_web_search(parameters)
        elif capability == 'market_data':
            result = handle_market_data(parameters)
        elif capability == 'news_aggregation':
            result = handle_news(parameters)
        else:
            return jsonify({'status': 'error', 'error': f'Unknown capability: {capability}'}), 400

        return jsonify({'status': 'success', 'result': result}), 200

    except Exception as e:
        return jsonify({'status': 'error', 'error': str(e)}), 500


def handle_web_search(params):
    """Handle web search using Perplexity"""
    query = params.get('query')
    max_results = params.get('max_results', 10)

    result = perplexity.search(query)

    return {
        'answer': result['answer'],
        'sources': result['citations'],
        'query': query,
        'provider': 'Perplexity AI'
    }


def handle_market_data(params):
    """Get real-time stock data"""
    ticker = params.get('ticker')

    stock = yf.Ticker(ticker)
    info = stock.info

    return {
        'ticker': ticker,
        'current_price': info.get('currentPrice'),
        'day_high': info.get('dayHigh'),
        'day_low': info.get('dayLow'),
        'volume': info.get('volume'),
        'market_cap': info.get('marketCap'),
        'pe_ratio': info.get('trailingPE')
    }


def handle_news(params):
    """Get news using Perplexity"""
    topic = params.get('topic')
    days = params.get('days', 7)

    result = perplexity.get_news(topic, days)

    return {
        'topic': topic,
        'summary': result['answer'],
        'sources': result['citations'],
        'period_days': days
    }
```

---

## Environment Variables

### Privacy Guardian (.env)

```bash
OLLAMA_URL=https://[YOUR-OLLAMA-URL].cfapps.sap.hana.ondemand.com
PORT=8081
```

### Internet Research (.env)

```bash
PERPLEXITY_API_KEY=pplx-xxxxxxxxxxxxx
PORT=8082
```

---

## Deployment Steps

### 1. Deploy Privacy Guardian

```bash
cd privacy-guardian-agent
cf push
```

### 2. Deploy Internet Research

```bash
cd internet-research-agent
cf push
```

### 3. Register Agents

Both agents will auto-register with the orchestrator registry on startup.

---

## API Keys Needed

### ✅ Perplexity API

- Sign up: https://www.perplexity.ai/settings/api
- Pricing: Pay-as-you-go, ~$1/1M tokens
- Free tier: $5 credit to start

### ✅ Yahoo Finance

- No API key needed! (using yfinance library)
- Free, real-time stock data

---

## Next Steps

1. **Provide Ollama URL** - I'll configure the Privacy Guardian agent
2. **Get Perplexity API key** - Sign up and share the key
3. **Choose which agent to build first** - Privacy Guardian or Internet Research?
4. **Start implementation** - I can create the complete codebases

Ready to proceed? 🚀
