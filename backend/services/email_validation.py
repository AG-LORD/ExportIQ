import asyncio
import logging

from dns.exception import DNSException
from dns.resolver import NXDOMAIN, NoAnswer, NoNameservers, Timeout
from dns.resolver import Resolver
from email_validator import EmailNotValidError, validate_email

from ..schemas.lead import EmailValidationResult

logger = logging.getLogger(__name__)


def _check_mx(domain: str) -> bool | None:
    resolver = Resolver()
    resolver.lifetime = 4
    try:
        answers = resolver.resolve(domain, "MX")
        return bool(answers)
    except (NXDOMAIN, NoAnswer):
        return False
    except (Timeout, NoNameservers, DNSException):
        logger.warning("MX lookup unavailable for domain %s", domain)
        return None


async def validate_email_address(email: str | None) -> EmailValidationResult:
    if not email:
        return EmailValidationResult(
            email=None,
            status="unverified",
            syntax_valid=False,
            domain_has_mx=None,
            message="No email address is available.",
        )

    try:
        normalized = validate_email(email, check_deliverability=False).normalized
    except EmailNotValidError as exc:
        return EmailValidationResult(
            email=email,
            status="invalid",
            syntax_valid=False,
            domain_has_mx=None,
            message=str(exc),
        )

    domain = normalized.rsplit("@", 1)[1]
    domain_has_mx = await asyncio.to_thread(_check_mx, domain)
    if domain_has_mx is False:
        return EmailValidationResult(
            email=normalized,
            status="invalid",
            syntax_valid=True,
            domain_has_mx=False,
            message="The domain does not publish an MX record.",
        )
    if domain_has_mx is None:
        return EmailValidationResult(
            email=normalized,
            status="unverified",
            syntax_valid=True,
            domain_has_mx=None,
            message="Syntax is valid, but MX verification was unavailable.",
        )
    return EmailValidationResult(
        email=normalized,
        status="valid",
        syntax_valid=True,
        domain_has_mx=True,
        message="Syntax is valid and the domain publishes MX records. Mailbox existence is not verified.",
    )
