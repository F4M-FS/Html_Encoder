import os
import base64
import zlib
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, IntPrompt
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import box
from rich.layout import Layout
from rich.live import Live
from rich.text import Text
import pyfiglet
from time import sleep

console = Console()
OUTPUT_PREFIX = "protected_"

def protect_html(html_code):
    compressed = zlib.compress(
        html_code.encode("utf-8"),
        level=9
    )
    
    encoded = base64.b64encode(
        compressed
    ).decode()
    
    protected = f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Protected</title>
</head>

<body>

<script>

(function(){{

const data = "{encoded}";

async function decode(){{

    const binary = atob(data);

    const bytes = new Uint8Array(binary.length);

    for(let i = 0; i < binary.length; i++) {{
        bytes[i] = binary.charCodeAt(i);
    }}

    const stream = new DecompressionStream("deflate");

    const writer = stream.writable.getWriter();

    writer.write(bytes);

    writer.close();

    const buffer = await new Response(
        stream.readable
    ).arrayBuffer();

    return new TextDecoder().decode(buffer);
}}

decode().then(html => {{

    document.open();
    document.write(html);
    document.close();

}});

}})();

</script>

</body>
</html>
"""
    
    return protected

def get_html_files():
    current_folder = Path(".")
    html_files = [
        f for f in current_folder.glob("*.html")
        if not f.name.startswith(OUTPUT_PREFIX)
    ]
    return sorted(html_files, key=lambda x: x.name)

def display_banner():
    banner_text = pyfiglet.figlet_format("HTML Protector", font="slant")
    colored_banner = Text(banner_text, style="bold cyan")
    console.print(Panel(colored_banner, box=box.DOUBLE_EDGE, border_style="cyan"))
    
    subtitle = Text("Advanced HTML Protection Tool", style="italic yellow")
    console.print(Panel(subtitle, box=box.HEAVY, border_style="yellow", padding=(0, 20)))
    console.print()

def display_stats(html_files):
    total_files = len(html_files)
    total_size = sum(f.stat().st_size for f in html_files)
    
    stats_table = Table(title="📊 Directory Statistics", box=box.ROUNDED, border_style="green")
    stats_table.add_column("Metric", style="bold cyan", width=20)
    stats_table.add_column("Value", style="bold yellow", width=20)
    
    stats_table.add_row("📁 HTML Files Found", str(total_files))
    stats_table.add_row("💾 Total Size", format_size(total_size))
    stats_table.add_row("🎯 Output Prefix", f"[red]{OUTPUT_PREFIX}[/red]")
    
    console.print(stats_table)
    console.print()

def format_size(size):
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024.0:
            return f"{size:.2f} {unit}"
        size /= 1024.0
    return f"{size:.2f} TB"

def display_files_table(html_files):
    if not html_files:
        console.print(Panel("[red]⚠️ No unprotected HTML files found![/red]", box=box.HEAVY))
        return False
    
    table = Table(title="📄 Available HTML Files", box=box.HEAVY_EDGE, border_style="blue")
    table.add_column("No.", style="bold cyan", width=6, justify="center")
    table.add_column("Filename", style="bold green", width=40)
    table.add_column("Size", style="yellow", width=12, justify="right")
    table.add_column("Status", style="white", width=15, justify="center")
    
    for idx, file in enumerate(html_files, start=1):
        size = format_size(file.stat().st_size)
        status = "[green]✓ Available[/green]"
        table.add_row(str(idx), file.name, size, status)
    
    console.print(table)
    console.print()
    return True

def show_file_preview(file_path):
    try:
        content = file_path.read_text(encoding='utf-8')
        preview_length = min(500, len(content))
        
        preview_panel = Panel(
            content[:preview_length] + ("\n...\n[dim](Preview truncated)[/dim]" if len(content) > preview_length else ""),
            title=f"📖 Preview: {file_path.name}",
            border_style="magenta",
            box=box.ROUNDED,
            padding=(1, 2)
        )
        console.print(preview_panel)
        console.print()
        return True
    except Exception as e:
        console.print(f"[red]❌ Error loading preview: {e}[/red]")
        return False

def protect_with_animation(selected_file):
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True,
    ) as progress:
        task = progress.add_task("[cyan]🔒 Protecting file...", total=None)
        
        try:
            html_code = selected_file.read_text(encoding='utf-8')
            
            progress.update(task, description="[yellow]📦 Compressing data...")
            sleep(0.3)
            
            protected_html = protect_html(html_code)
            
            progress.update(task, description="[yellow]💾 Writing protected file...")
            sleep(0.3)
            
            output_name = OUTPUT_PREFIX + selected_file.stem + ".html"
            Path(output_name).write_text(protected_html, encoding='utf-8')
            
            progress.update(task, description="[green]✅ Protection complete!")
            sleep(0.5)
            
            return output_name
            
        except Exception as e:
            progress.update(task, description=f"[red]❌ Error: {e}[/red]")
            sleep(1)
            return None

def display_protection_result(original_file, output_name, original_size, new_size):
    result_table = Table(title="✨ Protection Result", box=box.DOUBLE_EDGE, border_style="green")
    result_table.add_column("Property", style="bold cyan", width=20)
    result_table.add_column("Value", style="bold yellow", width=40)
    
    result_table.add_row("📄 Original File", original_file.name)
    result_table.add_row("💾 Output File", f"[green]{output_name}[/green]")
    result_table.add_row("📏 Original Size", format_size(original_size))
    result_table.add_row("🔒 Protected Size", format_size(new_size))
    
    if new_size < original_size:
        saved = original_size - new_size
        percent = (saved / original_size) * 100
        result_table.add_row("💪 Compression", f"[bold green]Saved {format_size(saved)} ({percent:.1f}%)[/bold green]")
    else:
        result_table.add_row("💪 Compression", "[yellow]Minimal compression achieved[/yellow]")
    
    console.print(result_table)
    
    success_icon = "✓" * 5
    console.print(Panel(
        f"[bold green]{success_icon} File Protected Successfully! {success_icon}[/bold green]\n"
        f"[cyan]📁 Location:[/cyan] [yellow]{Path(output_name).absolute()}[/yellow]",
        box=box.HEAVY,
        border_style="green"
    ))

def main():
    console.clear()
    display_banner()
    
    html_files = get_html_files()
    display_stats(html_files)
    
    if not display_files_table(html_files):
        console.print("\n[yellow]💡 Tip: Place some HTML files in the current directory and try again![/yellow]")
        return
    
    while True:
        try:
            choice = IntPrompt.ask(
                "\n[bold cyan]📌 Enter file number to protect[/bold cyan]",
                choices=[str(i) for i in range(1, len(html_files) + 1)],
                show_choices=False
            )
            
            if 1 <= choice <= len(html_files):
                selected_file = html_files[choice - 1]
                break
            else:
                console.print("[red]❌ Invalid number! Please try again.[/red]")
                
        except KeyboardInterrupt:
            console.print("\n[yellow]👋 Goodbye![/yellow]")
            return
        except Exception:
            console.print("[red]❌ Please enter a valid number![/red]")
    
    # Show confirmation and preview
    console.print()
    console.print(Panel(
        f"[bold yellow]📁 Selected:[/bold yellow] [cyan]{selected_file.name}[/cyan]",
        box=box.ROUNDED,
        border_style="blue"
    ))
    
    # Ask for preview
    show_preview = Prompt.ask(
        "\n[dim]Show file preview?[/dim]",
        choices=["y", "n"],
        default="n"
    )
    
    if show_preview.lower() == 'y':
        console.print()
        show_file_preview(selected_file)
    
    # Confirm protection
    confirm = Prompt.ask(
        "\n[bold yellow]⚡ Ready to protect this file?[/bold yellow]",
        choices=["y", "n"],
        default="y"
    )
    
    if confirm.lower() != 'y':
        console.print("[yellow]❌ Operation cancelled.[/yellow]")
        return
    
    # Get original size
    original_size = selected_file.stat().st_size
    
    # Protect the file
    output_name = protect_with_animation(selected_file)
    
    if output_name:
        new_size = Path(output_name).stat().st_size
        console.print()
        display_protection_result(selected_file, output_name, original_size, new_size)
    else:
        console.print(Panel(
            "[red]❌ Failed to protect the file![/red]",
            box=box.HEAVY,
            border_style="red"
        ))
    
    # Ask for another operation
    console.print()
    another = Prompt.ask(
        "[bold cyan]🔄 Protect another file?[/bold cyan]",
        choices=["y", "n"],
        default="n"
    )
    
    if another.lower() == 'y':
        console.print("\n" * 2)
        main()
    else:
        console.print(Panel(
            "[bold green]🙏 Thanks for using HTML Protector![/bold green]\n"
            "[dim]Stay secure! 🔒[/dim]",
            box=box.DOUBLE_EDGE,
            border_style="green"
        ))

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n\n[yellow]👋 Exited by user. Goodbye![/yellow]")
    except Exception as e:
        console.print(f"\n[red]❌ Unexpected error: {e}[/red]")