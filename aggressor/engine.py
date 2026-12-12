"""
Aggressor Engine — Complete script execution environment
Supports event-driven scripting with built-in functions and variable scoping
"""

import re
import time
import json
import threading
import logging
import traceback
from typing import Dict, List, Any, Optional, Callable, Union, Set
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.server import manager, db, CONFIG


class ScriptEvent(Enum):
    """Events that can trigger scripts"""
    BEACON_ONLINE = "beacon_online"
    BEACON_OFFLINE = "beacon_offline"
    BEACON_HEARTBEAT = "beacon_heartbeat"
    BEACON_KILLED = "beacon_killed"
    BEACON_LOST = "beacon_lost"
    TASK_ADDED = "task_added"
    TASK_COMPLETED = "task_completed"
    TASK_FAILED = "task_failed"
    IMPLANT_REGISTERED = "implant_registered"
    IMPLANT_UPDATED = "implant_updates"
    LISTENER_STARTED = "listener_started"
    LISTENER_STOPPED = "listener_stopped"
    CREDENTIALS_FOUND = "credentials_found"
    PIVOT_CREATED = "pivot_created"
    REPORT_GENERATED = "report_generated"
    TIMER = "timer"
    STARTUP = "startup"
    SHUTDOWN = "shutdown"


@dataclass
class ScriptContext:
    """Execution context for a script"""
    script_name: str = ""
    variables: Dict[str, Any] = field(default_factory=dict)
    functions: Dict[str, Callable] = field(default_factory=dict)
    event_handlers: Dict[str, List[Callable]] = field(default_factory=lambda: defaultdict(list))
    timers: List[Dict[str, Any]] = field(default_factory=list)
    running: bool = True
    parent: Optional['ScriptContext'] = None
    
    def get_var(self, name: str, default: Any = None) -> Any:
        """Get a variable by name (searches parent contexts)"""
        if name in self.variables:
            return self.variables[name]
        if self.parent:
            return self.parent.get_var(name, default)
        return default
    
    def set_var(self, name: str, value: Any):
        """Set a variable in this context"""
        self.variables[name] = value
    
    def has_var(self, name: str) -> bool:
        """Check if a variable exists in this context or parent"""
        if name in self.variables:
            return True
        if self.parent:
            return self.parent.has_var(name)
        return False
    
    def call_function(self, name: str, *args) -> Any:
        """Call a function by name"""
        if name in self.functions:
            return self.functions[name](*args)
        if self.parent:
            return self.parent.call_function(name, *args)
        raise NameError(f"Function '{name}' not found")
    
    def trigger_event(self, event: str, *args, **kwargs):
        """Trigger all handlers for an event"""
        if event in self.event_handlers:
            for handler in self.event_handlers[event]:
                try:
                    handler(*args, **kwargs)
                except Exception as e:
                    logging.error(f"Event handler error: {e}")
        if self.parent:
            self.parent.trigger_event(event, *args, **kwargs)


class AggressorEngine:
    """
    Complete script execution engine for Aggressor-like scripts
    
    Features:
    - Event-driven execution
    - Variable scoping
    - Timer support
    - Built-in and user functions
    - Script reloading
    - Error handling
    """
    
    def __init__(self):
        self._contexts: Dict[str, ScriptContext] = {}
        self._global_context = ScriptContext(script_name="global")
        self._lock = threading.RLock()
        self._script_files: Dict[str, str] = {}
        self._loaded_scripts: Set[str] = set()
        self._timer_thread: Optional[threading.Thread] = None
        self._timer_running: bool = False
        self._event_hooks: List[Callable] = []
        
        # Register built-in functions
        self._register_builtins()
        
        # Start timer thread
        self._start_timer_thread()
        
        # Load default scripts
        self._load_default_scripts()
    
    def _register_builtins(self):
        """Register built-in functions"""
        from .functions import BuiltinFunctions
        builtins = BuiltinFunctions(self)
        
        for name, func in builtins.get_functions().items():
            self._global_context.functions[name] = func
    
    def _start_timer_thread(self):
        """Start the timer thread for scheduled events"""
        self._timer_running = True
        self._timer_thread = threading.Thread(target=self._timer_loop, daemon=True)
        self._timer_thread.start()
    
    def _timer_loop(self):
        """Main timer loop"""
        while self._timer_running:
            try:
                time.sleep(1)
                # Check timers in all contexts
                with self._lock:
                    for ctx in self._contexts.values():
                        for timer in ctx.timers:
                            if timer["interval"] <= 0:
                                continue
                            timer["elapsed"] += 1
                            if timer["elapsed"] >= timer["interval"]:
                                timer["elapsed"] = 0
                                try:
                                    ctx.call_function(timer["callback"])
                                except Exception as e:
                                    logging.error(f"Timer callback error: {e}")
            except Exception as e:
                logging.error(f"Timer loop error: {e}")
    
    def _load_default_scripts(self):
        """Load default Aggressor scripts from directory"""
        script_dir = "aggressor/scripts"
        if os.path.exists(script_dir):
            for f in os.listdir(script_dir):
                if f.endswith((".aggressor", ".cna")):
                    path = os.path.join(script_dir, f)
                    try:
                        self.load_script(path)
                    except Exception as e:
                        logging.error(f"Failed to load script {f}: {e}")
    
    def load_script(self, script_path: str) -> bool:
        """
        Load and execute an Aggressor script
        
        Args:
            script_path: Path to the script file
            
        Returns:
            True if successful, False otherwise
        """
        if not os.path.exists(script_path):
            logging.error(f"Script not found: {script_path}")
            return False
        
        try:
            with open(script_path, 'r') as f:
                content = f.read()
            
            # Create script context
            script_name = os.path.basename(script_path)
            context = ScriptContext(
                script_name=script_name,
                parent=self._global_context
            )
            
            # Parse and execute
            self._execute_script(content, context)
            
            # Store context
            with self._lock:
                self._contexts[script_name] = context
                self._loaded_scripts.add(script_name)
                self._script_files[script_name] = script_path
            
            logging.info(f"Loaded script: {script_name}")
            self._trigger_event("script_loaded", script_name)
            
            # Trigger startup event
            context.trigger_event(ScriptEvent.STARTUP.value)
            
            return True
            
        except Exception as e:
            logging.error(f"Failed to load script {script_path}: {e}")
            traceback.print_exc()
            return False
    
    def unload_script(self, script_name: str) -> bool:
        """Unload a loaded script"""
        with self._lock:
            if script_name not in self._contexts:
                return False
            
            # Trigger shutdown event
            context = self._contexts[script_name]
            context.trigger_event(ScriptEvent.SHUTDOWN.value)
            
            # Remove context
            del self._contexts[script_name]
            self._loaded_scripts.discard(script_name)
            self._script_files.pop(script_name, None)
            
            logging.info(f"Unloaded script: {script_name}")
            self._trigger_event("script_unloaded", script_name)
            return True
    
    def reload_script(self, script_name: str) -> bool:
        """Reload a script"""
        if script_name not in self._script_files:
            return False
        
        script_path = self._script_files[script_name]
        self.unload_script(script_name)
        return self.load_script(script_path)
    
    def reload_all(self) -> int:
        """Reload all loaded scripts"""
        count = 0
        for script_name in list(self._loaded_scripts):
            if self.reload_script(script_name):
                count += 1
        return count
    
    def _execute_script(self, content: str, context: ScriptContext):
        """
        Execute script content in a context
        
        Args:
            content: Script content
            context: Execution context
        """
        lines = content.split('\n')
        i = 0
        
        while i < len(lines):
            line = lines[i].strip()
            if not line or line.startswith('#'):
                i += 1
                continue
            
            # Handle multi-line statements
            if line.startswith(('on ', 'function ', 'if ', 'while ', 'for ', 'foreach ')):
                block_lines, i = self._parse_block(lines, i)
                self._execute_block('\n'.join(block_lines), context)
            else:
                self._execute_statement(line, context)
                i += 1
    
    def _parse_block(self, lines: List[str], start_idx: int) -> Tuple[List[str], int]:
        """Parse a block of code (handles braces)"""
        block = []
        i = start_idx
        brace_count = 0
        started = False
        
        while i < len(lines):
            line = lines[i].strip()
            if not line:
                i += 1
                continue
            
            # Count braces
            open_braces = line.count('{')
            close_braces = line.count('}')
            
            if open_braces > 0:
                started = True
                brace_count += open_braces
            
            if started:
                block.append(line)
            
            if close_braces > 0:
                brace_count -= close_braces
            
            if started and brace_count == 0:
                break
            
            i += 1
        
        return block, i + 1
    
    def _execute_block(self, block: str, context: ScriptContext):
        """Execute a block of code"""
        lines = block.split('\n')
        first_line = lines[0].strip()
        
        # Parse the first line
        if first_line.startswith('on '):
            self._parse_on_event(first_line, '\n'.join(lines[1:-1]), context)
        elif first_line.startswith('function '):
            self._parse_function(first_line, '\n'.join(lines[1:-1]), context)
        elif first_line.startswith('if '):
            self._parse_if(first_line, '\n'.join(lines[1:-1]), context)
        elif first_line.startswith('while '):
            self._parse_while(first_line, '\n'.join(lines[1:-1]), context)
        elif first_line.startswith('for '):
            self._parse_for(first_line, '\n'.join(lines[1:-1]), context)
        elif first_line.startswith('foreach '):
            self._parse_foreach(first_line, '\n'.join(lines[1:-1]), context)
    
    def _parse_on_event(self, line: str, body: str, context: ScriptContext):
        """Parse an 'on' event handler"""
        # Format: on event_name {
        parts = line[3:].strip().split('{')
        if not parts:
            return
        
        event_name = parts[0].strip()
        
        # Create event handler
        def handler(*args, **kwargs):
            # Execute body with args available as $1, $2, etc.
            exec_context = ScriptContext(
                script_name=f"{context.script_name}:{event_name}",
                parent=context
            )
            # Set positional arguments
            for idx, arg in enumerate(args, 1):
                exec_context.set_var(str(idx), arg)
            # Execute body
            self._execute_body(body, exec_context)
        
        context.event_handlers[event_name].append(handler)
        
        # Also register with the global event system if it's a known event
        try:
            event_enum = ScriptEvent(event_name)
            self._register_event_handler(event_name, handler)
        except ValueError:
            pass
    
    def _parse_function(self, line: str, body: str, context: ScriptContext):
        """Parse a function definition"""
        # Format: function name(arg1, arg2) {
        match = re.match(r'function\s+(\w+)\s*\(([^)]*)\)\s*\{?', line)
        if not match:
            return
        
        func_name = match.group(1)
        param_names = [p.strip() for p in match.group(2).split(',') if p.strip()]
        
        def func(*args):
            exec_context = ScriptContext(
                script_name=f"{context.script_name}:{func_name}",
                parent=context
            )
            # Bind parameters
            for idx, name in enumerate(param_names):
                if idx < len(args):
                    exec_context.set_var(name, args[idx])
                else:
                    exec_context.set_var(name, None)
            # Execute body
            result = self._execute_body(body, exec_context)
            return result
        
        context.functions[func_name] = func
    
    def _parse_if(self, line: str, body: str, context: ScriptContext):
        """Parse an if statement"""
        # Format: if (condition) {
        match = re.match(r'if\s*\((.+)\)\s*\{?', line)
        if not match:
            return
        
        condition = match.group(1).strip()
        
        # Evaluate condition
        try:
            result = self._evaluate_expression(condition, context)
            if result:
                self._execute_body(body, context)
        except Exception as e:
            logging.error(f"If condition error: {e}")
    
    def _parse_while(self, line: str, body: str, context: ScriptContext):
        """Parse a while loop"""
        match = re.match(r'while\s*\((.+)\)\s*\{?', line)
        if not match:
            return
        
        condition = match.group(1).strip()
        
        try:
            while self._evaluate_expression(condition, context):
                self._execute_body(body, context)
        except Exception as e:
            logging.error(f"While loop error: {e}")
    
    def _parse_for(self, line: str, body: str, context: ScriptContext):
        """Parse a for loop"""
        # Format: for (var = start; var < end; var++) {
        match = re.match(r'for\s*\((.+);(.+);(.+)\)\s*\{?', line)
        if not match:
            return
        
        init = match.group(1).strip()
        condition = match.group(2).strip()
        increment = match.group(3).strip()
        
        try:
            # Execute initialization
            self._execute_statement(init, context)
            
            while self._evaluate_expression(condition, context):
                self._execute_body(body, context)
                # Execute increment
                self._execute_statement(increment, context)
        except Exception as e:
            logging.error(f"For loop error: {e}")
    
    def _parse_foreach(self, line: str, body: str, context: ScriptContext):
        """Parse a foreach loop"""
        # Format: foreach var in list {
        match = re.match(r'foreach\s+(\w+)\s+in\s+([^\s{]+)\s*\{?', line)
        if not match:
            return
        
        var_name = match.group(1)
        iterable = match.group(2).strip()
        
        try:
            # Get iterable value
            value = self._evaluate_expression(iterable, context)
            if not isinstance(value, (list, tuple, dict)):
                value = [value]
            
            for item in value:
                context.set_var(var_name, item)
                self._execute_body(body, context)
        except Exception as e:
            logging.error(f"Foreach loop error: {e}")
    
    def _execute_body(self, body: str, context: ScriptContext):
        """Execute a block body"""
        lines = body.split('\n')
        result = None
        
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            result = self._execute_statement(line, context)
        
        return result
    
    def _execute_statement(self, line: str, context: ScriptContext) -> Any:
        """Execute a single statement"""
        # Skip comments
        if line.startswith('#'):
            return None
        
        # Return statement
        if line.startswith('return '):
            expr = line[7:].strip()
            return self._evaluate_expression(expr, context)
        
        # Variable assignment
        if '=' in line and not line.strip().startswith('if'):
            parts = line.split('=', 1)
            if len(parts) == 2:
                var_name = parts[0].strip()
                expr = parts[1].strip()
                value = self._evaluate_expression(expr, context)
                context.set_var(var_name, value)
                return value
        
        # Function call
        if '(' in line and ')' in line:
            return self._call_function(line, context)
        
        # Expression evaluation
        return self._evaluate_expression(line, context)
    
    def _call_function(self, line: str, context: ScriptContext) -> Any:
        """Call a function from a statement"""
        # Parse function name and arguments
        match = re.match(r'(\w+)\s*\(([^)]*)\)', line)
        if not match:
            return None
        
        func_name = match.group(1)
        args_str = match.group(2)
        
        # Parse arguments
        args = []
        if args_str.strip():
            for arg in self._split_args(args_str):
                args.append(self._evaluate_expression(arg.strip(), context))
        
        # Find and call function
        if func_name in context.functions:
            return context.functions[func_name](*args)
        elif context.parent and func_name in context.parent.functions:
            return context.parent.functions[func_name](*args)
        else:
            logging.warning(f"Function '{func_name}' not found")
            return None
    
    def _split_args(self, args_str: str) -> List[str]:
        """Split arguments handling quoted strings and nested parentheses"""
        args = []
        current = ""
        depth = 0
        in_string = False
        
        for char in args_str:
            if char == '"':
                in_string = not in_string
                current += char
            elif char == '(' and not in_string:
                depth += 1
                current += char
            elif char == ')' and not in_string:
                depth -= 1
                current += char
            elif char == ',' and not in_string and depth == 0:
                args.append(current.strip())
                current = ""
            else:
                current += char
        
        if current.strip():
            args.append(current.strip())
        
        return args
    
    def _evaluate_expression(self, expr: str, context: ScriptContext) -> Any:
        """Evaluate an expression"""
        expr = expr.strip()
        
        # String literal
        if expr.startswith('"') and expr.endswith('"'):
            return expr[1:-1]
        
        # Number
        if re.match(r'^-?\d+\.?\d*$', expr):
            return float(expr) if '.' in expr else int(expr)
        
        # Boolean
        if expr.lower() in ('true', 'false'):
            return expr.lower() == 'true'
        
        # Null/None
        if expr.lower() in ('null', 'none', 'nil'):
            return None
        
        # Variable reference
        if re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', expr):
            return context.get_var(expr)
        
        # Array literal
        if expr.startswith('[') and expr.endswith(']'):
            items = expr[1:-1].split(',')
            return [self._evaluate_expression(item.strip(), context) for item in items if item.strip()]
        
        # Object literal
        if expr.startswith('{') and expr.endswith('}'):
            obj = {}
            # Simple key-value parsing
            inner = expr[1:-1]
            if inner.strip():
                for pair in self._split_args(inner):
                    if ':' in pair:
                        key, value = pair.split(':', 1)
                        obj[key.strip().strip('"')] = self._evaluate_expression(value.strip(), context)
            return obj
        
        # Arithmetic
        if any(op in expr for op in ['+', '-', '*', '/', '%']):
            try:
                return eval(expr, {}, {})
            except:
                pass
        
        # Function call in expression
        if '(' in expr and ')' in expr:
            return self._call_function(expr, context)
        
        return expr
    
    def _register_event_handler(self, event: str, handler: Callable):
        """Register an event handler with the global system"""
        # This allows scripts to listen to system events
        # Actual implementation would connect to manager event hooks
        pass
    
    def trigger_event(self, event: str, *args, **kwargs):
        """Trigger an event in all contexts"""
        with self._lock:
            for context in self._contexts.values():
                context.trigger_event(event, *args, **kwargs)
    
    def get_context(self, script_name: str) -> Optional[ScriptContext]:
        """Get a script context"""
        with self._lock:
            return self._contexts.get(script_name)
    
    def get_loaded_scripts(self) -> List[str]:
        """Get list of loaded script names"""
        with self._lock:
            return list(self._loaded_scripts)
    
    def get_script_content(self, script_name: str) -> Optional[str]:
        """Get the content of a loaded script"""
        if script_name in self._script_files:
            try:
                with open(self._script_files[script_name], 'r') as f:
                    return f.read()
            except:
                return None
        return None
    
    def create_timer(self, context: ScriptContext, callback: str, interval: int, repeat: bool = True):
        """Create a timer in a context"""
        timer = {
            "callback": callback,
            "interval": interval,
            "elapsed": 0,
            "repeat": repeat,
            "active": True
        }
        context.timers.append(timer)
    
    def register_event_hook(self, hook: Callable):
        """Register an event hook"""
        self._event_hooks.append(hook)
    
    def _trigger_event(self, event: str, *args, **kwargs):
        """Trigger event hooks"""
        for hook in self._event_hooks:
            try:
                hook(event, *args, **kwargs)
            except Exception as e:
                logging.error(f"Event hook error: {e}")
    
    def shutdown(self):
        """Shutdown the engine"""
        self._timer_running = False
        # Trigger shutdown events
        self.trigger_event(ScriptEvent.SHUTDOWN.value)


# ─── Convenience Functions ───

def create_script_template(name: str, description: str = "") -> str:
    """Create an Aggressor script template"""
    return f'''# {name}.aggressor
# {description}
# HAVEN ULTIMATE Aggressor Script

# Startup event
on startup {{
    console("[*] {name} loaded");
}}

# Event handler example
on beacon_online {{
    console("[*] Beacon online: " + $1);
    # $1 is the implant ID
}}

# Function definition
function example_function($param1, $param2) {{
    console("[*] Function called with: " + $param1 + ", " + $param2);
    return $param1 + $param2;
}}

# Timer example
# timer example_timer 10 {{
#     console("[*] Timer triggered");
# }}

# Shutdown event
on shutdown {{
    console("[*] {name} unloaded");
}}
'''


def validate_script(content: str) -> List[str]:
    """Validate an Aggressor script"""
    errors = []
    lines = content.split('\n')
    
    for i, line in enumerate(lines, 1):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        
        # Check for unclosed braces
        if line.count('{') > line.count('}'):
            errors.append(f"Line {i}: Unclosed brace")
        
        # Check for unmatched quotes
        if line.count('"') % 2 != 0:
            errors.append(f"Line {i}: Unmatched quote")
    
    return errors
