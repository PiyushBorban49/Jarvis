import sys
import os

# Add backend to path
sys.path.append(os.path.join(os.getcwd(), 'backend'))

from utils.dom_utils import DOMTreeSerializer

def test_serializer():
    test_elements = [
        {
            'index': 0,
            'tag': 'button',
            'text': 'Login',
            'role': 'button',
            'rect': {'x': 100, 'y': 200, 'width': 50, 'height': 20}
        },
        {
            'index': 1,
            'tag': 'input',
            'placeholder': 'Enter email',
            'rect': {'x': 100, 'y': 150, 'width': 200, 'height': 30}
        }
    ]
    
    result = DOMTreeSerializer.serialize(test_elements)
    print("Serialized DOM Tree:")
    print(result)
    
    # Check if sorted by y then x
    lines = result.split('\n')
    assert "input" in lines[0]
    assert "button" in lines[1]
    print("\n✓ Test passed!")

if __name__ == "__main__":
    test_elements = [
        {
            'index': 0,
            'tag': 'button',
            'text': 'Login',
            'role': 'button',
            'rect': {'x': 100, 'y': 200, 'width': 50, 'height': 20}
        },
        {
            'index': 1,
            'tag': 'input',
            'placeholder': 'Enter email',
            'rect': {'x': 100, 'y': 150, 'width': 200, 'height': 30}
        }
    ]
    
    result = DOMTreeSerializer.serialize(test_elements)
    print("Serialized DOM Tree:")
    print(result)
    
    # Check if sorted by y then x
    lines = result.split('\n')
    if "input" in lines[0] and "button" in lines[1]:
        print("\n✓ Test passed!")
    else:
        print("\n❌ Test failed: Sorting issue")
        sys.exit(1)
