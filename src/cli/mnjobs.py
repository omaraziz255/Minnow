"""
Minnow CLI Jobs
"""
from typing import Optional
import json
import typer
from rich.console import Console
from rich.table import Table
from src.cli.http import client

app = typer.Typer(add_completion=False)
console = Console()

#------------- Nodes -------------
node = typer.Typer(help="Node operations")
app.add_typer(node, name="node")

@node.command("list")
def node_list():
    """List nodes"""
    with client() as c:
        r = c.get("/api/v1/nodes")
        r.raise_for_status()
        nodes = r.json()
    table = Table(title="Nodes")
    for col in ["Name", "State", "Total CPUs", "Total Memory(MB)",
    "TotalGPUs", "GPU Labels", "Features"]:
        table.add_column(col)
    for n in nodes:
        table.add_row(
            n["name"], n["state"],
            str(n["cpus_total"]),
            str(n["mem_total_mb"]),
            str(n["gpus_total"]),
            json.dumps(n["gpu_labels"]),
            json.dumps(n["features"]),
        )
    console.print(table)

#------------- Jobs -------------
job = typer.Typer(help="Job operations")
app.add_typer(job, name="job")

@job.command("submit")
def job_submit(
    name: str = typer.Option("job", "--name", help="Job name"),
    user: str = typer.Option(..., "--user", help="User name"),
    partition: str = typer.Option("cpu", "--partition", help="Partition"),
    cpus: int = typer.Option(1, "--cpus", help="Number of CPUs"),
    mem: str = typer.Option("1G", "--mem", help="E.g 1024M, 1G"),
    gpus: int = typer.Option(0, "--gpus", help="Number of GPUs"),
    time: str = typer.Option("60m", "--time", help="E.g 30m, 2h, 3600s"),
    constraint: Optional[str] = typer.Option(None, "--constraint", help="Constraint expression"),
    cmd: str = typer.Option(..., "--cmd", help="Command String, quoted"),
):
    """Submit job"""
    def parse_mem_mb(s: str) -> int:
        s = s.lower().strip()
        if s.endswith("g"):
            return int(float(s[:-1]) * 1024)
        if s.endswith("m"):
            return int(s[:-1])
        return int(s)

    def parse_time_s(s: str) -> int:
        s = s.lower().strip()
        if s.endswith("h"):
            return int(float(s[:-1]) * 3600)
        if s.endswith("m"):
            return int(float(s[:-1]) * 60)
        if s.endswith("s"):
            return int(s[:-1])
        return int(s)

    payload = {
        "name": name,
        "user": user,
        "partition": partition,
        "cpus": cpus,
        "mem_mb": parse_mem_mb(mem),
        "gpus": gpus,
        "time_limit_s": parse_time_s(time),
        "constraint_expr": constraint,
        "cmd": cmd,
        "env": {},
    }

    with client() as c:
        r = c.post("/api/v1/jobs", json=payload)
        r.raise_for_status()
        j = r.json()
    console.print("[bold green]Submitted[/bold green] job: ", j)

@job.command("ls")
def job_ls(state: Optional[str] =
typer.Option(None, "--state", help="pending | running | completed | failed | cancelled")):
    """List jobs"""
    params = {"state": state} if state else None
    with client() as c:
        r = c.get("/api/v1/jobs", params=params)
        r.raise_for_status()
        jobs = r.json()
    table = Table(title=f"Jobs{'  (' + state + ')' if state else ''}")
    for col in ["ID", "Name", "User", "Partition", "State", "CPUs", "Memory(MB)",
    "GPUs", "Time Limit(s)", "Submitted At"]:
        table.add_column(col)
    for j in jobs:
        table.add_row(
            str(j["id"]), j["name"], j["user"], j["partition"], j["state"],
            str(j["cpus"]), str(j["mem_mb"]), str(j["gpus"]), str(j["time_limit_s"]),
            j["submitted_at"] or ""
            )
    console.print(table)

@job.command("cancel")
def job_cancel(job_id: int):
    """Cancel job"""
    with client() as c:
        r = c.post(f"/api/v1/jobs/{job_id}/cancel")
        r.raise_for_status()
        print("Canceled (requested): ", r.json())

if __name__ == "__main__":
    app()
