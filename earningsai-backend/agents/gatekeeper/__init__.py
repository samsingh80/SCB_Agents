"""
GateKeeper Agent - Document Validation and Compliance Gateway

Validates document metadata, checks copyright compliance, and routes to 
appropriate processing paths with user prompt support.
"""

from .gatekeeper_agent import GateKeeperAgent
from .decision_engine import make_validation_decision_permissive
from .pattern_detector import PatternDetector

__version__ = "1.0.0"
__all__ = ['GateKeeperAgent',
           'make_validation_decision_permissive', 'PatternDetector']
