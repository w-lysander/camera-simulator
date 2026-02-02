"""
Verification of step-by-step simulation logic
"""
import sys
import os
import threading
import time

# Add current dir to path
sys.path.insert(0, os.getcwd())

from simulator.pipeline import PipelineSimulator, PipelineMode

def test_step_logic():
    print("Testing Step-by-Step Logic...")
    sim = PipelineSimulator("ISP7")
    sim.set_step_mode(True)
    
    steps_reached = []
    
    def on_step_wait(node_id):
        print(f"  PAUSED at: {node_id}")
        steps_reached.append(node_id)
        # Simulate pressing "Next" after a short delay
        threading.Timer(0.1, sim.next_step).start()
        
    sim.register_callback("on_step_wait", on_step_wait)
    
    # Run preview (only first 3 nodes to save time)
    # We'll just run the whole thing but quickly
    sim.set_simulation_speed(3.0)
    result = sim.run_preview()
    
    print(f"\nSimulation finished. Success: {result.success}")
    print(f"Steps reached: {len(steps_reached)}")
    
    if len(steps_reached) > 0 and result.success:
        print("✓ Step-by-step execution verified")
        return True
    else:
        print("✗ Step-by-step execution failed")
        return False

if __name__ == "__main__":
    if test_step_logic():
        print("\nStep simulation verification PASSED!")
    else:
        print("\nStep simulation verification FAILED!")
        exit(1)
