"""Output only fixed success or coordinates for an offline synthetic smoke test."""
import re
import sys
import xml.etree.ElementTree as ET

PACKAGE = 'org.comunidadtelebots.dev'


def probe(mode, xml):
    nodes = [node for node in ET.fromstring(xml).iter('node') if node.get('package') == PACKAGE]
    if mode == 'welcome':
        for node in nodes:
            label = ' '.join((node.get('text') or node.get('content-desc') or '').casefold().split())
            if label != 'start messaging' or node.get('enabled') != 'true' or node.get('clickable') != 'true':
                continue
            b = re.fullmatch(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', node.get('bounds', ''))
            if b:
                left, top, right, bottom = map(int, b.groups())
                if right > left and bottom > top:
                    return f'{(left + right) // 2} {(top + bottom) // 2}'
    elif mode == 'sign-in':
        # The offline onboarding flow enters LoginActivity's phone form.
        labels = {(node.get('text') or node.get('content-desc') or '').strip().casefold() for node in nodes}
        if labels.intersection({'your phone', 'phone number', 'your phone number'}) and any(
            node.get('class') == 'android.widget.EditText' and node.get('enabled') == 'true' for node in nodes
        ):
            return 'phone-form'
    return None


if __name__ == '__main__':
    try:
        with open(sys.argv[2], 'rb') as surface:
            match = probe(sys.argv[1], surface.read())
    except (OSError, ET.ParseError):
        raise SystemExit(1) from None
    if match is None:
        raise SystemExit(1)
    print(match)
