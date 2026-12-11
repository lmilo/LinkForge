"""Anonimización de datos personales de los clics antes de guardarlos."""
import ipaddress

USER_AGENT_MAX = 200


def anonymize_ip(raw: str | None) -> str | None:
    """Trunca la IP: IPv4 a /24 y IPv6 a /48. Devuelve None si no es válida."""
    if not raw:
        return None
    try:
        ip = ipaddress.ip_address(raw.strip())
    except ValueError:
        return None
    if isinstance(ip, ipaddress.IPv6Address):
        if ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        else:
            return str(ipaddress.ip_network(f'{ip}/48', strict=False).network_address)
    return str(ipaddress.ip_network(f'{ip}/24', strict=False).network_address)


def client_ip(request, trust_forwarded: bool) -> str | None:
    """IP del cliente. X-Forwarded-For solo se respeta si hay un proxy propio."""
    if trust_forwarded:
        forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
        if forwarded:
            return forwarded.split(',')[-1].strip()
    return request.META.get('REMOTE_ADDR')
