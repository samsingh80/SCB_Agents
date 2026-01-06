#!/usr/bin/env python3
"""
Transformer Inference Module for MCP Server

This module provides transformer-based inference capabilities
that can be integrated with the MCP server for advanced text analysis.
"""

import torch
from transformers import pipeline, AutoTokenizer, AutoModel
import logging
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)

class TransformerInference:
    """Transformer inference handler for various NLP tasks"""
    
    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.models = {}
        self.initialize_models()
        
    def initialize_models(self):
        """Initialize commonly used models"""
        try:
            # Sentiment Analysis
            self.models['sentiment'] = pipeline(
                "sentiment-analysis",
                model="cardiffnlp/twitter-roberta-base-sentiment-latest",
                device=0 if torch.cuda.is_available() else -1
            )
            
            # Named Entity Recognition
            self.models['ner'] = pipeline(
                "ner",
                model="dbmdz/bert-large-cased-finetuned-conll03-english",
                aggregation_strategy="simple",
                device=0 if torch.cuda.is_available() else -1
            )
            
            # Text Summarization
            self.models['summarization'] = pipeline(
                "summarization",
                model="facebook/bart-large-cnn",
                device=0 if torch.cuda.is_available() else -1
            )
            
            # Question Answering
            self.models['qa'] = pipeline(
                "question-answering",
                model="distilbert-base-cased-distilled-squad",
                device=0 if torch.cuda.is_available() else -1
            )
            
            logger.info(f"Initialized transformer models on device: {self.device}")
            
        except Exception as e:
            logger.error(f"Error initializing transformer models: {str(e)}")
            self.models = {}
    
    def analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """Analyze sentiment of text"""
        try:
            if 'sentiment' not in self.models:
                return {"error": "Sentiment model not available"}
                
            result = self.models['sentiment'](text)
            return {
                "sentiment": result[0]['label'],
                "confidence": result[0]['score'],
                "text": text
            }
        except Exception as e:
            logger.error(f"Error in sentiment analysis: {str(e)}")
            return {"error": str(e)}
    
    def extract_entities(self, text: str) -> Dict[str, Any]:
        """Extract named entities from text"""
        try:
            if 'ner' not in self.models:
                return {"error": "NER model not available"}
                
            entities = self.models['ner'](text)
            return {
                "entities": entities,
                "text": text,
                "entity_count": len(entities)
            }
        except Exception as e:
            logger.error(f"Error in entity extraction: {str(e)}")
            return {"error": str(e)}
    
    def summarize_text(self, text: str, max_length: int = 150, min_length: int = 30) -> Dict[str, Any]:
        """Summarize long text"""
        try:
            if 'summarization' not in self.models:
                return {"error": "Summarization model not available"}
            
            # Check if text is long enough to summarize
            if len(text.split()) < 50:
                return {
                    "summary": text,
                    "message": "Text too short to summarize effectively"
                }
                
            result = self.models['summarization'](
                text,
                max_length=max_length,
                min_length=min_length,
                do_sample=False
            )
            
            return {
                "summary": result[0]['summary_text'],
                "original_length": len(text.split()),
                "summary_length": len(result[0]['summary_text'].split())
            }
        except Exception as e:
            logger.error(f"Error in text summarization: {str(e)}")
            return {"error": str(e)}
    
    def answer_question(self, question: str, context: str) -> Dict[str, Any]:
        """Answer question based on context"""
        try:
            if 'qa' not in self.models:
                return {"error": "QA model not available"}
                
            result = self.models['qa'](question=question, context=context)
            return {
                "answer": result['answer'],
                "confidence": result['score'],
                "start": result['start'],
                "end": result['end'],
                "question": question
            }
        except Exception as e:
            logger.error(f"Error in question answering: {str(e)}")
            return {"error": str(e)}
    
    def analyze_earnings_text(self, text: str) -> Dict[str, Any]:
        """Comprehensive analysis of earnings-related text"""
        try:
            results = {
                "text": text,
                "analysis": {}
            }
            
            # Sentiment analysis
            sentiment = self.analyze_sentiment(text)
            results["analysis"]["sentiment"] = sentiment
            
            # Entity extraction
            entities = self.extract_entities(text)
            results["analysis"]["entities"] = entities
            
            # Summarization (if text is long enough)
            if len(text.split()) > 50:
                summary = self.summarize_text(text)
                results["analysis"]["summary"] = summary
            
            # Extract financial entities (companies, numbers, etc.)
            financial_entities = [
                entity for entity in entities.get("entities", [])
                if entity.get("entity_group") in ["ORG", "MONEY", "PERCENT"]
            ]
            results["analysis"]["financial_entities"] = financial_entities
            
            return results
            
        except Exception as e:
            logger.error(f"Error in earnings text analysis: {str(e)}")
            return {"error": str(e)}
    
    def batch_analyze(self, texts: List[str], task: str = "sentiment") -> List[Dict[str, Any]]:
        """Batch analysis for multiple texts"""
        try:
            results = []
            
            for text in texts:
                if task == "sentiment":
                    result = self.analyze_sentiment(text)
                elif task == "entities":
                    result = self.extract_entities(text)
                elif task == "summary":
                    result = self.summarize_text(text)
                else:
                    result = {"error": f"Unknown task: {task}"}
                
                results.append(result)
            
            return results
            
        except Exception as e:
            logger.error(f"Error in batch analysis: {str(e)}")
            return [{"error": str(e)} for _ in texts]

# Global instance
transformer_inference = TransformerInference()

# Convenience functions for MCP integration
def analyze_document_sentiment(text: str) -> Dict[str, Any]:
    """Analyze sentiment of document text"""
    return transformer_inference.analyze_sentiment(text)

def extract_document_entities(text: str) -> Dict[str, Any]:
    """Extract entities from document text"""
    return transformer_inference.extract_entities(text)

def summarize_document(text: str) -> Dict[str, Any]:
    """Summarize document text"""
    return transformer_inference.summarize_text(text)

def analyze_earnings_document(text: str) -> Dict[str, Any]:
    """Comprehensive earnings document analysis"""
    return transformer_inference.analyze_earnings_text(text)
