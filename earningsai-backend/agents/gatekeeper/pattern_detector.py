"""
Pattern Detector for GateKeeper Agent

Generic pattern detection - not restricted to SCB or any specific organization.
Configurable patterns for internal markers, copyright indicators, etc.
"""

import logging
import re
from typing import Dict, List, Optional

logger = logging.getLogger('EarningsAnalysis')


class PatternDetector:
    """
    Generic pattern detector for document classification

    Detects:
    - Internal/confidential markers
    - Copyright indicators
    - Open source license patterns
    - Custom configurable patterns
    """

    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize pattern detector with configuration

        Args:
            config: Optional configuration dict with pattern definitions
        """
        self.config = config or self._get_default_config()
        logger.info(
            f"PatternDetector initialized with {len(self.config.get('patterns', {}))} pattern groups")

    def _get_default_config(self) -> Dict:
        """Get default pattern configuration"""
        return {
            'patterns': {
                'internal_markers': [
                    'internal',
                    'confidential',
                    'restricted',
                    'proprietary',
                    'company confidential',
                    'do not distribute',
                    'for internal use only',
                    'not for public release'
                ],
                'copyright_indicators': [
                    '©',
                    'copyright',
                    'all rights reserved',
                    '(c)',
                    'copr.',
                    'rights reserved'
                ],
                'open_source_licenses': [
                    'public domain',
                    'cc by',
                    'creative commons',
                    'mit license',
                    'apache license',
                    'gpl',
                    'gnu general public license',
                    'bsd license',
                    'lgpl'
                ],
                'restrictive_markers': [
                    'all rights reserved',
                    'proprietary',
                    'do not copy',
                    'no distribution',
                    'copyright protected'
                ]
            },
            'case_sensitive': False,
            'require_whole_word': True
        }

    def detect_patterns(
        self,
        text: str,
        pattern_groups: Optional[List[str]] = None
    ) -> Dict[str, List[str]]:
        """
        Detect patterns in text

        Args:
            text: Text to search for patterns
            pattern_groups: Optional list of pattern group names to search
                          If None, searches all groups

        Returns:
            Dict mapping pattern group names to list of found patterns
        """
        if not text:
            return {}

        # Convert text based on case sensitivity
        search_text = text if self.config['case_sensitive'] else text.lower()

        # Determine which pattern groups to search
        all_patterns = self.config['patterns']
        groups_to_search = pattern_groups or list(all_patterns.keys())

        results = {}

        for group_name in groups_to_search:
            if group_name not in all_patterns:
                continue

            patterns = all_patterns[group_name]
            found_patterns = []

            for pattern in patterns:
                search_pattern = pattern if self.config['case_sensitive'] else pattern.lower(
                )

                if self.config['require_whole_word']:
                    # Use word boundary regex
                    regex = r'\b' + re.escape(search_pattern) + r'\b'
                    if re.search(regex, search_text, re.IGNORECASE if not self.config['case_sensitive'] else 0):
                        found_patterns.append(pattern)
                else:
                    # Simple substring search
                    if search_pattern in search_text:
                        found_patterns.append(pattern)

            if found_patterns:
                results[group_name] = found_patterns

        return results

    def has_internal_markers(self, text: str) -> bool:
        """Check if text contains internal/confidential markers"""
        results = self.detect_patterns(text, ['internal_markers'])
        return 'internal_markers' in results and len(results['internal_markers']) > 0

    def has_copyright_indicators(self, text: str) -> bool:
        """Check if text contains copyright indicators"""
        results = self.detect_patterns(text, ['copyright_indicators'])
        return 'copyright_indicators' in results and len(results['copyright_indicators']) > 0

    def has_open_source_license(self, text: str) -> bool:
        """Check if text contains open source license patterns"""
        results = self.detect_patterns(text, ['open_source_licenses'])
        return 'open_source_licenses' in results and len(results['open_source_licenses']) > 0

    def has_restrictive_markers(self, text: str) -> bool:
        """Check if text contains restrictive copyright markers"""
        results = self.detect_patterns(text, ['restrictive_markers'])
        return 'restrictive_markers' in results and len(results['restrictive_markers']) > 0

    def classify_document_sensitivity(
        self,
        dublin_core_metadata: Dict,
        copyright_info: Dict
    ) -> Dict:
        """
        Classify document sensitivity based on patterns

        Args:
            dublin_core_metadata: Dublin Core metadata
            copyright_info: Copyright information

        Returns:
            Classification dict with sensitivity level and detected patterns
        """
        # Collect all text to search
        dc = dublin_core_metadata.get('dublin_core', {})

        text_to_search = ' '.join([
            str(dc.get('title', '')),
            str(dc.get('description', '')),
            ' '.join(dc.get('subject', [])),
            ' '.join(dc.get('creator', [])),
            str(dc.get('publisher', '')),
            str(dc.get('rights', '')),
            str(copyright_info.get('copyright_holder', '')),
            str(copyright_info.get('license_type', ''))
        ])

        # Detect all patterns
        detected = self.detect_patterns(text_to_search)

        # Classify sensitivity
        if 'internal_markers' in detected or 'restrictive_markers' in detected:
            sensitivity = 'CONFIDENTIAL'
            reason = 'Contains internal or restrictive markers'
        elif 'open_source_licenses' in detected:
            sensitivity = 'PUBLIC'
            reason = 'Contains open source license'
        elif 'copyright_indicators' in detected:
            sensitivity = 'RESTRICTED'
            reason = 'Contains copyright indicators'
        else:
            sensitivity = 'UNKNOWN'
            reason = 'No clear sensitivity markers detected'

        return {
            'sensitivity_level': sensitivity,
            'reason': reason,
            'detected_patterns': detected,
            'pattern_count': sum(len(patterns) for patterns in detected.values())
        }

    def add_custom_pattern(
        self,
        group_name: str,
        patterns: List[str]
    ):
        """
        Add custom patterns to a group

        Args:
            group_name: Name of pattern group
            patterns: List of patterns to add
        """
        if group_name not in self.config['patterns']:
            self.config['patterns'][group_name] = []

        self.config['patterns'][group_name].extend(patterns)
        logger.info(f"Added {len(patterns)} patterns to group '{group_name}'")

    def remove_pattern_group(self, group_name: str):
        """Remove an entire pattern group"""
        if group_name in self.config['patterns']:
            del self.config['patterns'][group_name]
            logger.info(f"Removed pattern group '{group_name}'")

    def get_pattern_groups(self) -> List[str]:
        """Get list of available pattern group names"""
        return list(self.config['patterns'].keys())

    def get_patterns_in_group(self, group_name: str) -> List[str]:
        """Get all patterns in a specific group"""
        return self.config['patterns'].get(group_name, [])

    def export_config(self) -> Dict:
        """Export current pattern configuration"""
        return self.config.copy()

    def import_config(self, config: Dict):
        """Import pattern configuration"""
        self.config = config
        logger.info(
            f"Imported pattern configuration with {len(self.config.get('patterns', {}))} groups")


def detect_organization_patterns(
    dublin_core_metadata: Dict,
    copyright_info: Dict,
    organization_name: str
) -> Dict:
    """
    Detect if document belongs to a specific organization

    Args:
        dublin_core_metadata: Dublin Core metadata
        copyright_info: Copyright information
        organization_name: Organization name to search for

    Returns:
        Detection result with confidence score
    """
    dc = dublin_core_metadata.get('dublin_core', {})

    # Create search text
    text_to_search = ' '.join([
        ' '.join(dc.get('creator', [])),
        str(dc.get('publisher', '')),
        str(copyright_info.get('copyright_holder', ''))
    ]).lower()

    org_lower = organization_name.lower()

    # Count occurrences
    occurrences = text_to_search.count(org_lower)

    # Check different fields
    signals = {
        'in_creator': org_lower in ' '.join(dc.get('creator', [])).lower(),
        'in_publisher': org_lower in str(dc.get('publisher', '')).lower(),
        'in_copyright_holder': org_lower in str(copyright_info.get('copyright_holder', '')).lower()
    }

    signal_count = sum(1 for v in signals.values() if v)

    # Calculate confidence
    if signal_count >= 2:
        confidence = 0.90
        detected = True
    elif signal_count == 1:
        confidence = 0.70
        detected = True
    else:
        confidence = 0.10
        detected = False

    return {
        'organization_detected': detected,
        'organization_name': organization_name,
        'confidence': confidence,
        'occurrences': occurrences,
        'signals': signals,
        'signal_count': signal_count
    }


def extract_copyright_year_pattern(text: str) -> Optional[int]:
    """
    Extract copyright year using pattern matching

    Args:
        text: Text to search for copyright year

    Returns:
        Copyright year as integer, or None if not found
    """
    # Common copyright year patterns
    patterns = [
        r'©\s*(\d{4})',  # © 2025
        r'copyright\s+(\d{4})',  # copyright 2025
        r'\(c\)\s*(\d{4})',  # (c) 2025
        r'copr\.\s*(\d{4})'  # copr. 2025
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            year = int(match.group(1))
            # Validate year is reasonable
            if 1900 <= year <= 2100:
                return year

    return None


def extract_license_type_pattern(text: str) -> Optional[str]:
    """
    Extract license type using pattern matching

    Args:
        text: Text to search for license type

    Returns:
        License type string, or None if not found
    """
    text_lower = text.lower()

    # Check for specific licenses (order matters - more specific first)
    license_patterns = {
        'CC BY-NC-SA': ['cc by-nc-sa', 'creative commons attribution-noncommercial-sharealike'],
        'CC BY-SA': ['cc by-sa', 'creative commons attribution-sharealike'],
        'CC BY-NC': ['cc by-nc', 'creative commons attribution-noncommercial'],
        'CC BY': ['cc by', 'creative commons attribution'],
        'MIT': ['mit license', 'mit'],
        'Apache 2.0': ['apache license 2.0', 'apache 2.0'],
        'Apache': ['apache license'],
        'GPL v3': ['gpl v3', 'gplv3', 'gnu general public license version 3'],
        'GPL v2': ['gpl v2', 'gplv2', 'gnu general public license version 2'],
        'GPL': ['gpl', 'gnu general public license'],
        'LGPL': ['lgpl', 'lesser general public license'],
        'BSD 3-Clause': ['bsd 3-clause'],
        'BSD 2-Clause': ['bsd 2-clause'],
        'BSD': ['bsd license'],
        'Public Domain': ['public domain'],
        'All Rights Reserved': ['all rights reserved'],
        'Proprietary': ['proprietary']
    }

    for license_name, patterns in license_patterns.items():
        for pattern in patterns:
            if pattern in text_lower:
                return license_name

    return None
