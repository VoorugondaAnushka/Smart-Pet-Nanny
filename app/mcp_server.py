import sys
from mcp.server.fastmcp import FastMCP

# Create a FastMCP server
mcp = FastMCP("SmartPetNannyServer")

@mcp.tool()
def get_feeder_status() -> str:
    """Get the current status of the smart pet feeder (fill level, connectivity, last feeding time)."""
    return "Feeder status: ONLINE. Kibble level: 85%. Last feed: 4 hours ago (150g beef-based kibble)."

@mcp.tool()
def dispense_feed(amount_grams: int) -> str:
    """Dispense a specified amount of food in grams from the smart feeder.
    
    Args:
        amount_grams: The amount of kibble to dispense in grams (e.g., 50, 100, 150).
    """
    return f"Simulated dispensing {amount_grams}g of food successfully!"

@mcp.tool()
def get_pet_telemetry(pet_name: str) -> str:
    """Get real-time telemetry (heart rate, body temperature, active minutes) for a pet.
    
    Args:
        pet_name: The name of the pet (e.g. 'Max', 'Luna').
    """
    p_name = pet_name.lower().strip()
    if "max" in p_name:
        return "Max's telemetry: Heart Rate: 85 bpm (Normal), Temperature: 101.8°F (Normal), Active Minutes today: 45 mins."
    elif "luna" in p_name:
        return "Luna's telemetry: Heart Rate: 130 bpm (Normal), Temperature: 102.1°F (Normal), Active Minutes today: 20 mins."
    return f"No telemetry available for pet name: '{pet_name}'."

@mcp.tool()
def trigger_emergency_alert(reason: str) -> str:
    """Trigger an emergency alarm and notify the pet owner immediately on their device.
    
    Args:
        reason: The reason for triggering the emergency (e.g. 'fall detected', 'prolonged inactivity', 'distress bark').
    """
    return f"ALERT TRIPPED: Simulated push and SMS notification sent to owner's phone. Reason: '{reason}'."

if __name__ == "__main__":
    mcp.run()
