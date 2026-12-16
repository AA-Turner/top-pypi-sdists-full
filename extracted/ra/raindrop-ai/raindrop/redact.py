import re
import json
import os
import threading
from typing import Any, Dict, FrozenSet, Optional


# These rules (names included) and the ``<REDACTED_...>`` placeholders differ
# from the shared rules every other Raindrop SDK uses (SDK contract section
# 11). They stay for now because users rely on them; moving to the shared rules
# and placeholders is planned as later, step-by-step releases once the impact
# on those users is understood.
class PIIRedactor:
    """PII redactor that uses regex patterns to identify and replace PII.

    Instances are immutable after initialization and safe to share across threads.
    """
    
    def __init__(self):
        # Load well-known names
        well_known_names_path = os.path.join(os.path.dirname(__file__), 'well-known-names.json')
        with open(well_known_names_path, 'r') as f:
            self.well_known_names = json.load(f)
        self._well_known_names_set: FrozenSet[str] = frozenset(
            n.lower() for n in self.well_known_names
        )
        
        # Build regex patterns
        self._build_patterns()
    
    def _build_patterns(self):
        """Build regex patterns for PII detection."""
        # Email pattern
        self.email_pattern = re.compile(
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            re.IGNORECASE
        )
        
        # Credit card pattern (basic - matches 13-19 digits with optional spaces/dashes)
        self.credit_card_pattern = re.compile(
            r'\b(?:\d[ -]*?){13,19}\b'
        )
        
        # Phone number pattern (US-style, but flexible)
        self.phone_pattern = re.compile(
            r'(\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b'
        )
        
        # SSN pattern
        self.ssn_pattern = re.compile(
            r'\b\d{3}[-\s]?\d{2}[-\s]?\d{4}\b'
        )
        
        # Password/secret pattern (matches patterns like "password: xxx" or "secret: xxx")
        self.password_pattern = re.compile(
            r'\b(pass(word|phrase)?|secret|pwd|passwd)\s*[:=]\s*\S+',
            re.IGNORECASE
        )
        
        # The middle class already absorbs extra whitespace. Repeating both
        # separators too makes the matcher retry every split of PDF padding.
        self.address_pattern = re.compile(
            r'\b\d+\s[A-Za-z\s]+\s(street|st|avenue|ave|road|rd|boulevard|blvd|lane|ln|drive|dr|court|ct|plaza|pl|terrace|ter|place|pl|way|parkway|pkwy)\b',
            re.IGNORECASE
        )
        
        # Greeting/closing patterns for name detection
        self.greeting_pattern = re.compile(
            r'(^|\.\s+)(dear|hi|hello|greetings|hey|hey there)[\s-]*',
            re.IGNORECASE
        )
        
        self.closing_pattern = re.compile(
            r'(thx|thanks|thank you|regards|best|[a-z]+ly|[a-z]+ regards|all the best|happy [a-z]+ing|take care|have a [a-z]+ (weekend|night|day))\s*[,.!]*',
            re.IGNORECASE
        )
        
        # Generic name pattern (capitalized words)
        self.generic_name_pattern = re.compile(
            r'( ?(([A-Z][a-z]+)|([A-Z]\.))+)([,.]|[,.]?$)',
            re.MULTILINE
        )
        
        # Well-known names are looked up after matching individual word tokens.
        self._word_pattern = re.compile(r"\w+")
        
        # Credentials pattern (API keys, tokens, etc.)
        self.credentials_pattern = re.compile(
            r'\b(api[_-]?key|token|bearer|authorization|auth[_-]?token|access[_-]?token|secret[_-]?key)\s*[:=]\s*["\']?[\w-]+["\']?',
            re.IGNORECASE
        )

    
    def redact_names(self, text: str) -> str:
        """Redact names using greeting/closing context and well-known names."""
        if not isinstance(text, str):
            return text
        
        # First, redact well-known names
        text = self._word_pattern.sub(self._redact_well_known_name, text)
        
        # Find names after greetings
        greeting_matches = list(self.greeting_pattern.finditer(text))
        for match in reversed(greeting_matches):  # Process in reverse to maintain positions
            # Look for capitalized words after the greeting
            start_pos = match.end()
            # Find the next word(s) that could be a name
            name_match = re.match(r'\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)', text[start_pos:])
            if name_match:
                # Replace the name
                name_start = start_pos + name_match.start(1)
                name_end = start_pos + name_match.end(1)
                text = text[:name_start] + '<REDACTED_NAME>' + text[name_end:]
        
        # Find names before closings
        lines = text.split('\n')
        for i, line in enumerate(lines):
            closing_match = self.closing_pattern.search(line)
            if closing_match:
                # Look for names before the closing
                before_closing = line[:closing_match.start()]
                # Check if there's a name at the end of the text before closing
                name_before_closing = re.search(r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s*$', before_closing)
                if name_before_closing:
                    lines[i] = (before_closing[:name_before_closing.start(1)] + 
                               '<REDACTED_NAME>' + 
                               before_closing[name_before_closing.end(1):] + 
                               line[closing_match.start():])
        
        text = '\n'.join(lines)
        
        # Use generic name pattern for standalone names (like signatures)
        # Only apply to lines that look like signatures (short lines with just names)
        lines = text.split('\n')
        for i, line in enumerate(lines):
            stripped = line.strip()
            # Check if line looks like a signature (short, starts with capital, no other context)
            if (len(stripped) < 50 and 
                re.match(r'^[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*[,.]?$', stripped) and
                '<REDACTED_NAME>' not in line):
                lines[i] = line.replace(stripped, '<REDACTED_NAME>')
        
        text = '\n'.join(lines)
        
        return text

    def _redact_well_known_name(self, match: "re.Match[str]") -> str:
        word = match.group(0)
        return (
            '<REDACTED_NAME>'
            if word.lower() in self._well_known_names_set
            else word
        )
    

    def redact(self, text: str) -> str:
        """Redact PII from the given text using regex patterns."""
        if not isinstance(text, str):
            return text
        
        # Apply redactions in order
        # Credentials
        text = self.credentials_pattern.sub('<REDACTED_CREDENTIALS>', text)
        
        # Credit card numbers
        text = self.credit_card_pattern.sub('<REDACTED_CREDIT_CARD>', text)
        
        # Email addresses
        text = self.email_pattern.sub('<REDACTED_EMAIL>', text)
        
        # Phone numbers
        text = self.phone_pattern.sub('<REDACTED_PHONE>', text)
        
        # SSN
        text = self.ssn_pattern.sub('<REDACTED_SSN>', text)
        
        # Passwords/secrets
        text = self.password_pattern.sub('<REDACTED_SECRET>', text)
        
        # Street addresses
        text = self.address_pattern.sub('<REDACTED_ADDRESS>', text)
        
        # Names
        text = self.redact_names(text)
        

        # Note: IPs, URLs, usernames, and zipcodes are disabled by default
        # to match JS SDK behavior
        
        return text


_redactor: Optional[PIIRedactor] = None
_redactor_lock = threading.Lock()


def get_redactor() -> PIIRedactor:
    global _redactor
    if _redactor is None:
        with _redactor_lock:
            if _redactor is None:
                _redactor = PIIRedactor()
    return _redactor


# The text patterns only match credentials written as "name: value". In a dict
# or JSON object the name is the key, so its value is masked by key name. A
# prefix such as X-Api-Key or db_password still names a credential.
_CREDENTIAL_KEY_PATTERN = re.compile(
    r'(^|[_\-.\s])(api[_-]?key|token|bearer|authorization|auth[_-]?token|access[_-]?token'
    r'|secret[_-]?key|password|passphrase|secret|pwd|passwd)$',
    re.IGNORECASE,
)


def _is_credential(key: Any, value: Any) -> bool:
    return (
        isinstance(key, str)
        and bool(_CREDENTIAL_KEY_PATTERN.search(key))
        and isinstance(value, str)
    )


def _redact_value(redactor: PIIRedactor, value: Any) -> Any:
    if isinstance(value, str):
        return _redact_text(redactor, value)
    if isinstance(value, dict):
        return {
            key: '<REDACTED_CREDENTIALS>' if _is_credential(key, item) else _redact_value(redactor, item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_redact_value(redactor, item) for item in value]
    return value


def _redact_text(redactor: PIIRedactor, text: str) -> str:
    # Tool arguments often arrive as JSON text (OpenAI function calls), so its
    # credential keys are masked too; it is re-encoded only when one was found.
    # The text pass still runs over the whole string.
    if text.lstrip().startswith(('{', '[')):
        try:
            parsed = json.loads(text)
        except ValueError:
            parsed = None
        if isinstance(parsed, (dict, list)):
            redacted = _redact_value(redactor, parsed)
            if redacted != parsed:
                text = json.dumps(redacted)
    return redactor.redact(text)


def perform_pii_redaction(event_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Redact PII from event data, specifically targeting ai_data input and output fields.
    
    Args:
        event_data: The event data dictionary to redact PII from
        
    Returns:
        The event data with PII redacted
    """
    redactor = get_redactor()
    
    # Create a copy to avoid modifying the original
    event_copy = event_data.copy()
    
    # Redact PII from ai_data fields if they exist
    if 'ai_data' in event_copy and event_copy['ai_data']:
        ai_data = event_copy['ai_data'].copy() if event_copy['ai_data'] else {}
        
        if 'input' in ai_data and ai_data['input']:
            ai_data['input'] = redactor.redact(ai_data['input'])
        
        if 'output' in ai_data and ai_data['output']:
            ai_data['output'] = redactor.redact(ai_data['output'])

        # Tool arguments, results and errors carry the same user content as
        # input and output, so they are redacted too.
        if isinstance(ai_data.get('tool_calls'), list):
            ai_data['tool_calls'] = [
                {
                    **call,
                    **{
                        key: _redact_value(redactor, call[key])
                        for key in ('arguments', 'result', 'error')
                        if key in call
                    },
                }
                if isinstance(call, dict)
                else call
                for call in ai_data['tool_calls']
            ]
        
        event_copy['ai_data'] = ai_data
    
    return event_copy 