"""
Cloud Scaling & HPA Simulation
Simulates how the Kubernetes Horizontal Pod Autoscaler (HPA) manages 
resources during a massive traffic surge in a Luxury environment.
"""

import time
import numpy as np
import math
from loguru import logger
from rich.console import Console
from rich.table import Table
from rich.live import Live

console = Console()

class CloudScalingSimulator:
    """
    Simulates a production Kubernetes environment with an HPA controller.
    """
    
    def __init__(self, min_replicas=2, max_replicas=10, cpu_target=70):
        self.min_replicas = min_replicas
        self.max_replicas = max_replicas
        self.cpu_target = cpu_target
        
        # State
        self.current_replicas = min_replicas
        self.total_requests = 0
        self.cpu_load_per_replica = 20 # Baseline 20%
        self.system_time = 0 # Seconds
        
    def simulate_step(self, incoming_rps: int):
        """
        Processes one simulation time step (1 second).
        """
        self.system_time += 1
        self.total_requests += incoming_rps
        
        # 1. Calculate Load per Replica
        # Each replica can handle ~50 RPS at 100% CPU (Simulated)
        raw_load = incoming_rps / self.current_replicas
        self.cpu_load_per_replica = min(100.0, (raw_load / 50.0) * 100.0 + 10) # +10 baseline
        
        # 2. HPA Decision Logic
        # New Replicas = ceil[current replicas * (current CPU / target CPU)]
        if self.cpu_load_per_replica > self.cpu_target:
            desired = math.ceil(self.current_replicas * (self.cpu_load_per_replica / self.cpu_target))
            self.current_replicas = min(self.max_replicas, desired)
        elif self.cpu_load_per_replica < (self.cpu_target - 30) and self.current_replicas > self.min_replicas:
            # Scale down logic (conservative)
            self.current_replicas = max(self.min_replicas, self.current_replicas - 1)
            
        return {
            "time": self.system_time,
            "rps": incoming_rps,
            "replicas": self.current_replicas,
            "cpu_util": self.cpu_load_per_replica,
            "status": self._get_status()
        }
    
    def _get_status(self):
        if self.current_replicas >= self.max_replicas and self.cpu_load_per_replica > 90:
            return "[red]CRITICAL: CAPACITY REACHED[/red]"
        if self.cpu_load_per_replica > self.cpu_target:
            return "[yellow]SCALING UP...[/yellow]"
        if self.current_replicas > self.min_replicas and self.cpu_load_per_replica < 40:
            return "[cyan]SCALING DOWN...[/cyan]"
        return "[green]HEALTHY[/green]"

def run_scaling_simulation():
    """Run a 30-step simulation of a 'Black Friday' spike"""
    sim = CloudScalingSimulator()
    
    logger.info("Starting Cloud Scaling Simulation (Kubernetes HPA Emulator)")
    
    results = []
    
    # Phase 1: Baseline (5 steps)
    for _ in range(5):
        results.append(sim.simulate_step(40))
        
    # Phase 2: Massive Spike - Viral Launch (10 steps)
    logger.warning("VIRAL EVENT DETECTED: Incoming traffic surge!")
    for _ in range(10):
        # Peak at 800 RPS
        results.append(sim.simulate_step(np.random.randint(600, 900)))
        
    # Phase 3: Recovery (15 steps)
    logger.info("Event concluding. Monitoring scale-down...")
    for _ in range(15):
        results.append(sim.simulate_step(np.random.randint(30, 80)))
        
    # Generate Visualization Table
    table = Table(title="☁️ Cloud Resilience & HPA Scaling Test")
    table.add_column("Time (s)", justify="right")
    table.add_column("Traffic (RPS)", justify="right")
    table.add_column("Replicas", justify="center")
    table.add_column("Avg CPU (%)", justify="right")
    table.add_column("HPA Status", justify="left")
    
    for r in results:
        cpu_color = "red" if r['cpu_util'] > 85 else "yellow" if r['cpu_util'] > 70 else "green"
        table.add_row(
            str(r['time']),
            f"{r['rps']}",
            f"[bold]{r['replicas']}[/bold]",
            f"[{cpu_color}]{r['cpu_util']:.1f}%[/{cpu_color}]",
            r['status']
        )
        
    console.print(table)
    
    final_replicas = results[-1]['replicas']
    max_replicas = max(r['replicas'] for r in results)
    
    logger.success(f"Simulation Complete. Peak Replicas: {max_replicas}. Stabilized at {final_replicas}.")

if __name__ == "__main__":
    run_scaling_simulation()
