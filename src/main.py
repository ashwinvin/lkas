from sim import CarlaSim
import logging

if __name__ == "__main__":
    logging.getLogger().setLevel(logging.INFO)
    simulator = CarlaSim("LAPTOP-G1LR076G.local", True, ("640", "640"), (15, 15, 6), None) # type: ignore
    simulator.run()