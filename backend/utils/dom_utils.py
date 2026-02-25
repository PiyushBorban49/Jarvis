from typing import List

class DOMTreeSerializer:
    @staticmethod
    def serialize(elements: List[dict]) -> str:
        if not elements:
            return "No interactive elements found."
        
        # Sort by vertical then horizontal position
        sorted_elements = sorted(elements, key=lambda e: (e['rect']['y'], e['rect']['x']))
        
        lines = []
        for el in sorted_elements:
            idx = el.get('index', '?')
            tag = el.get('tag', 'div')
            text = el.get('text', '').strip()
            role = el.get('role', '')
            label = el.get('ariaLabel', '')
            placeholder = el.get('placeholder', '')
            
            # Construct a concise description
            desc = text if text else (label if label else placeholder)
            desc = desc.replace('\n', ' ')[:80]
            
            line = f"[{idx}] {tag}"
            if role: line += f"(role={role})"
            if desc: line += f': "{desc}"'
            
            lines.append(line)
            
        return "\n".join(lines)
