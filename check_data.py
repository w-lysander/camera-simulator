"""
Check for consistency between node_data.py nodes and flows
"""
import sys
import os

# Add current dir to path
sys.path.insert(0, os.getcwd())

def check_consistency():
    try:
        from data.node_data import NODE_DATA, PREVIEW_FLOW, CAPTURE_FLOW
        
        # Collect all nodes
        all_node_ids = set()
        for layer in NODE_DATA.values():
            for nid in layer.get("nodes", {}):
                all_node_ids.add(nid)
        
        print(f"Total nodes defined: {len(all_node_ids)}")
        
        # Check flows
        errors = 0
        for flow_name, flow in [("PREVIEW_FLOW", PREVIEW_FLOW), ("CAPTURE_FLOW", CAPTURE_FLOW)]:
            for i, (nid, action) in enumerate(flow):
                if nid not in all_node_ids:
                    print(f"Error in {flow_name} at index {i}: Node '{nid}' not found in NODE_DATA")
                    errors += 1
        
        if errors == 0:
            print("✓ All nodes in flows are present in NODE_DATA")
            return True
        else:
            print(f"✗ Found {errors} node identification errors")
            return False
            
    except Exception as e:
        print(f"Check failed: {e}")
        return False

if __name__ == "__main__":
    if check_consistency():
        print("\nConsistency check PASSED!")
    else:
        print("\nConsistency check FAILED!")
        exit(1)
