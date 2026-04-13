from rest_framework.exceptions import ValidationError

from .models import Host


def validate_host_selectors(values, selector_type: str) -> list[int]:
    if selector_type == "id":
        try:
            host_ids = [int(v) for v in values]
        except ValueError:
            raise ValidationError("When type=id, all values must be integers")
    elif selector_type == "hostname":
        hosts = Host.objects.filter(hostname__in=values, is_active=True)
        found = {h.hostname: h.id for h in hosts}
        missing = [v for v in values if v not in found]
        if missing:
            raise ValidationError(f"Hosts not found by hostname: {missing}")
        host_ids = [found[v] for v in values if v in found]
    else:
        raise ValidationError(f"Unknown selector type: {selector_type}")

    existing_ids = set(Host.objects.filter(id__in=host_ids).values_list("id", flat=True))
    missing = set(host_ids) - existing_ids
    if missing:
        raise ValidationError(f"Hosts not found: {sorted(missing)}")

    return list(existing_ids)