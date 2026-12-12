"""
Script Compiler — Compile Aggressor scripts to bytecode or optimized format
Validates syntax, optimizes, and prepares scripts for execution
"""

import re
import ast
import json
import hashlib
import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class BytecodeOp(Enum):
    """Bytecode operations"""
    NOP = 0
    PUSH = 1
    POP = 2
    LOAD = 3
    STORE = 4
    CALL = 5
    RETURN = 6
    JUMP = 7
    JMP_TRUE = 8
    JMP_FALSE = 9
    COMPARE = 10
    ADD = 11
    SUB = 12
    MUL = 13
    DIV = 14
    MOD = 15
    AND = 16
    OR = 17
    NOT = 18
    CONCAT = 19
    EVENT = 20
    FUNCTION = 21
    TIMER = 22


@dataclass
class Bytecode:
    """Compiled bytecode representation"""
    ops: List[Tuple[int, Any]] = field(default_factory=list)
    constants: List[Any] = field(default_factory=list)
    functions: Dict[str, int] = field(default_factory=dict)
    events: Dict[str, int] = field(default_factory=dict)
    imports: List[str] = field(default_factory=list)
    source_hash: str = ""
    version: str = "1.0"
    
    def add_op(self, op: int, arg: Any = None):
        """Add an operation"""
        self.ops.append((op, arg))
    
    def add_constant(self, value: Any) -> int:
        """Add a constant and return its index"""
        if value not in self.constants:
            self.constants.append(value)
        return self.constants.index(value)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "ops": [(op.value if isinstance(op, BytecodeOp) else op, arg) for op, arg in self.ops],
            "constants": self.constants,
            "functions": self.functions,
            "events": self.events,
            "imports": self.imports,
            "source_hash": self.source_hash,
            "version": self.version
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Bytecode":
        """Create from dictionary"""
        bc = cls()
        bc.ops = [(BytecodeOp(op) if isinstance(op, int) else op, arg) for op, arg in data.get("ops", [])]
        bc.constants = data.get("constants", [])
        bc.functions = data.get("functions", {})
        bc.events = data.get("events", {})
        bc.imports = data.get("imports", [])
        bc.source_hash = data.get("source_hash", "")
        bc.version = data.get("version", "1.0")
        return bc


class ScriptCompiler:
    """
    Compile Aggressor scripts to bytecode
    
    Features:
    - Lexical analysis
    - Syntax validation
    - Bytecode generation
    - Optimization
    - Debug symbols
    """
    
    def __init__(self):
        self._errors: List[str] = []
        self._warnings: List[str] = []
        self._bytecode = Bytecode()
        self._function_stack: List[str] = []
        self._event_stack: List[str] = []
        self._loop_stack: List[int] = []
        self._debug = False
    
    def compile(self, source: str, filename: str = "<string>") -> Bytecode:
        """
        Compile a script to bytecode
        
        Args:
            source: Script source code
            filename: Source filename (for error reporting)
            
        Returns:
            Compiled bytecode
            
        Raises:
            ValueError: On compilation errors
        """
        self._errors = []
        self._warnings = []
        self._bytecode = Bytecode()
        self._function_stack = []
        self._event_stack = []
        self._loop_stack = []
        
        # Calculate source hash
        self._bytecode.source_hash = hashlib.sha256(source.encode()).hexdigest()
        
        # Parse source
        lines = source.split('\n')
        i = 0
        
        while i < len(lines):
            line = lines[i].strip()
            if not line or line.startswith('#'):
                i += 1
                continue
            
            try:
                if line.startswith('on '):
                    i = self._compile_event(lines, i, filename)
                elif line.startswith('function '):
                    i = self._compile_function(lines, i, filename)
                elif line.startswith('timer '):
                    i = self._compile_timer(lines, i, filename)
                elif line.startswith('if '):
                    i = self._compile_if(lines, i, filename)
                elif line.startswith('while '):
                    i = self._compile_while(lines, i, filename)
                elif line.startswith('for '):
                    i = self._compile_for(lines, i, filename)
                elif line.startswith('foreach '):
                    i = self._compile_foreach(lines, i, filename)
                elif line.startswith('import '):
                    i = self._compile_import(lines, i, filename)
                else:
                    self._compile_statement(line, filename)
                    i += 1
            except Exception as e:
                self._error(f"Compilation error: {e}", filename, i)
                i += 1
        
        return self._bytecode
    
    def _compile_event(self, lines: List[str], start_idx: int, filename: str) -> int:
        """Compile an event handler"""
        line = lines[start_idx].strip()
        match = re.match(r'on\s+(\w+)\s*\{', line)
        if not match:
            self._error("Invalid event declaration", filename, start_idx)
            return start_idx + 1
        
        event_name = match.group(1)
        self._event_stack.append(event_name)
        
        # Parse body
        body, end_idx = self._parse_block(lines, start_idx + 1)
        
        # Add event to bytecode
        self._bytecode.events[event_name] = len(self._bytecode.ops)
        
        # Compile body
        for line in body:
            self._compile_statement(line.strip(), filename)
        
        self._event_stack.pop()
        return end_idx
    
    def _compile_function(self, lines: List[str], start_idx: int, filename: str) -> int:
        """Compile a function definition"""
        line = lines[start_idx].strip()
        match = re.match(r'function\s+(\w+)\s*\(([^)]*)\)\s*\{', line)
        if not match:
            self._error("Invalid function declaration", filename, start_idx)
            return start_idx + 1
        
        func_name = match.group(1)
        param_names = [p.strip() for p in match.group(2).split(',') if p.strip()]
        
        self._function_stack.append(func_name)
        
        # Parse body
        body, end_idx = self._parse_block(lines, start_idx + 1)
        
        # Add function to bytecode
        self._bytecode.functions[func_name] = len(self._bytecode.ops)
        
        # Compile body
        for line in body:
            self._compile_statement(line.strip(), filename)
        
        # Add return if not present
        self._bytecode.add_op(BytecodeOp.RETURN.value)
        
        self._function_stack.pop()
        return end_idx
    
    def _compile_timer(self, lines: List[str], start_idx: int, filename: str) -> int:
        """Compile a timer definition"""
        line = lines[start_idx].strip()
        match = re.match(r'timer\s+(\w+)\s+(\d+)\s*\{', line)
        if not match:
            self._error("Invalid timer declaration", filename, start_idx)
            return start_idx + 1
        
        timer_name = match.group(1)
        interval = int(match.group(2))
        
        # Parse body
        body, end_idx = self._parse_block(lines, start_idx + 1)
        
        # Compile body as function
        func_name = f"__timer_{timer_name}"
        self._bytecode.functions[func_name] = len(self._bytecode.ops)
        
        for line in body:
            self._compile_statement(line.strip(), filename)
        
        self._bytecode.add_op(BytecodeOp.RETURN.value)
        
        # Add timer info
        self._bytecode.add_constant({
            "name": timer_name,
            "interval": interval,
            "function": func_name
        })
        
        return end_idx
    
    def _compile_if(self, lines: List[str], start_idx: int, filename: str) -> int:
        """Compile an if statement"""
        line = lines[start_idx].strip()
        match = re.match(r'if\s*\((.+)\)\s*\{', line)
        if not match:
            self._error("Invalid if statement", filename, start_idx)
            return start_idx + 1
        
        condition = match.group(1)
        
        # Parse body
        body, end_idx = self._parse_block(lines, start_idx + 1)
        
        # Compile condition
        self._compile_expression(condition)
        
        # Compile body
        for line in body:
            self._compile_statement(line.strip(), filename)
        
        return end_idx
    
    def _compile_while(self, lines: List[str], start_idx: int, filename: str) -> int:
        """Compile a while loop"""
        line = lines[start_idx].strip()
        match = re.match(r'while\s*\((.+)\)\s*\{', line)
        if not match:
            self._error("Invalid while loop", filename, start_idx)
            return start_idx + 1
        
        condition = match.group(1)
        self._loop_stack.append(len(self._bytecode.ops))
        
        # Parse body
        body, end_idx = self._parse_block(lines, start_idx + 1)
        
        # Compile condition
        self._compile_expression(condition)
        
        # Compile body
        for line in body:
            self._compile_statement(line.strip(), filename)
        
        self._loop_stack.pop()
        return end_idx
    
    def _compile_for(self, lines: List[str], start_idx: int, filename: str) -> int:
        """Compile a for loop"""
        line = lines[start_idx].strip()
        match = re.match(r'for\s*\((.+);(.+);(.+)\)\s*\{', line)
        if not match:
            self._error("Invalid for loop", filename, start_idx)
            return start_idx + 1
        
        init, condition, increment = match.group(1), match.group(2), match.group(3)
        
        # Parse body
        body, end_idx = self._parse_block(lines, start_idx + 1)
        
        # Compile initialization
        self._compile_statement(init, filename)
        
        # Compile condition
        self._compile_expression(condition)
        
        # Compile body
        for line in body:
            self._compile_statement(line.strip(), filename)
        
        # Compile increment
        self._compile_statement(increment, filename)
        
        return end_idx
    
    def _compile_foreach(self, lines: List[str], start_idx: int, filename: str) -> int:
        """Compile a foreach loop"""
        line = lines[start_idx].strip()
        match = re.match(r'foreach\s+(\w+)\s+in\s+([^\s{]+)\s*\{', line)
        if not match:
            self._error("Invalid foreach loop", filename, start_idx)
            return start_idx + 1
        
        var_name, iterable = match.group(1), match.group(2)
        
        # Parse body
        body, end_idx = self._parse_block(lines, start_idx + 1)
        
        # Compile iterable
        self._compile_expression(iterable)
        
        # Compile body
        for line in body:
            self._compile_statement(line.strip(), filename)
        
        return end_idx
    
    def _compile_import(self, lines: List[str], start_idx: int, filename: str) -> int:
        """Compile an import statement"""
        line = lines[start_idx].strip()
        match = re.match(r'import\s+["\']([^"\']+)["\']', line)
        if match:
            self._bytecode.imports.append(match.group(1))
        return start_idx + 1
    
    def _compile_statement(self, line: str, filename: str):
        """Compile a single statement"""
        if not line or line.startswith('#'):
            return
        
        if '=' in line and not line.strip().startswith('if'):
            parts = line.split('=', 1)
            var_name = parts[0].strip()
            expr = parts[1].strip()
            self._compile_expression(expr)
            self._bytecode.add_op(BytecodeOp.STORE.value, var_name)
        elif line.startswith('return '):
            expr = line[7:].strip()
            self._compile_expression(expr)
            self._bytecode.add_op(BytecodeOp.RETURN.value)
        elif '(' in line and ')' in line:
            self._compile_function_call(line)
        else:
            self._compile_expression(line)
    
    def _compile_function_call(self, line: str):
        """Compile a function call"""
        match = re.match(r'(\w+)\s*\(([^)]*)\)', line)
        if not match:
            return
        
        func_name = match.group(1)
        args_str = match.group(2)
        
        # Parse arguments
        args = []
        if args_str.strip():
            for arg in self._split_args(args_str):
                self._compile_expression(arg.strip())
                args.append(arg.strip())
        
        # Push function name
        self._bytecode.add_op(BytecodeOp.PUSH.value, func_name)
        
        # Push argument count
        self._bytecode.add_op(BytecodeOp.PUSH.value, len(args))
        
        # Call function
        self._bytecode.add_op(BytecodeOp.CALL.value)
    
    def _compile_expression(self, expr: str):
        """Compile an expression"""
        expr = expr.strip()
        
        # String literal
        if expr.startswith('"') and expr.endswith('"'):
            const_idx = self._bytecode.add_constant(expr[1:-1])
            self._bytecode.add_op(BytecodeOp.PUSH.value, const_idx)
            return
        
        # Number
        if re.match(r'^-?\d+\.?\d*$', expr):
            const_idx = self._bytecode.add_constant(float(expr) if '.' in expr else int(expr))
            self._bytecode.add_op(BytecodeOp.PUSH.value, const_idx)
            return
        
        # Boolean
        if expr.lower() in ('true', 'false'):
            const_idx = self._bytecode.add_constant(expr.lower() == 'true')
            self._bytecode.add_op(BytecodeOp.PUSH.value, const_idx)
            return
        
        # Null/None
        if expr.lower() in ('null', 'none', 'nil'):
            const_idx = self._bytecode.add_constant(None)
            self._bytecode.add_op(BytecodeOp.PUSH.value, const_idx)
            return
        
        # Variable reference
        if re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', expr):
            self._bytecode.add_op(BytecodeOp.LOAD.value, expr)
            return
        
        # Function call in expression
        if '(' in expr and ')' in expr:
            self._compile_function_call(expr)
            return
        
        # Arithmetic
        if any(op in expr for op in ['+', '-', '*', '/', '%']):
            self._compile_arithmetic(expr)
            return
        
        # Default: push as constant
        const_idx = self._bytecode.add_constant(expr)
        self._bytecode.add_op(BytecodeOp.PUSH.value, const_idx)
    
    def _compile_arithmetic(self, expr: str):
        """Compile an arithmetic expression"""
        # Simple implementation - handle operator precedence
        ops = []
        values = []
        current = ""
        
        for char in expr:
            if char in '+-*/%':
                if current:
                    values.append(current.strip())
                ops.append(char)
                current = ""
            else:
                current += char
        
        if current:
            values.append(current.strip())
        
        # Compile values
        for val in values:
            self._compile_expression(val)
        
        # Apply operations
        for op in ops:
            if op == '+':
                self._bytecode.add_op(BytecodeOp.ADD.value)
            elif op == '-':
                self._bytecode.add_op(BytecodeOp.SUB.value)
            elif op == '*':
                self._bytecode.add_op(BytecodeOp.MUL.value)
            elif op == '/':
                self._bytecode.add_op(BytecodeOp.DIV.value)
            elif op == '%':
                self._bytecode.add_op(BytecodeOp.MOD.value)
    
    def _parse_block(self, lines: List[str], start_idx: int) -> Tuple[List[str], int]:
        """Parse a block of lines with braces"""
        block = []
        i = start_idx
        brace_count = 0
        started = False
        
        while i < len(lines):
            line = lines[i].strip()
            if not line and not started:
                i += 1
                continue
            
            if not started:
                started = True
            
            # Count braces
            open_braces = line.count('{')
            close_braces = line.count('}')
            
            if open_braces > 0:
                brace_count += open_braces
            
            if started:
                block.append(line)
            
            if close_braces > 0:
                brace_count -= close_braces
            
            if brace_count == 0:
                break
            
            i += 1
        
        # Remove trailing braces from last line
        if block:
            last_line = block[-1]
            if last_line.strip().startswith('}') or last_line.strip() == '}':
                block[-1] = ''
        
        return block, i + 1
    
    def _split_args(self, args_str: str) -> List[str]:
        """Split arguments handling nested structures"""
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
    
    def _error(self, message: str, filename: str = "<string>", line: int = 0):
        """Add an error"""
        self._errors.append(f"{filename}:{line}: {message}")
    
    def _warn(self, message: str, filename: str = "<string>", line: int = 0):
        """Add a warning"""
        self._warnings.append(f"{filename}:{line}: {message}")
    
    def get_errors(self) -> List[str]:
        """Get compilation errors"""
        return self._errors
    
    def get_warnings(self) -> List[str]:
        """Get compilation warnings"""
        return self._warnings
    
    def has_errors(self) -> bool:
        """Check if there are errors"""
        return len(self._errors) > 0
    
    def optimize(self, bytecode: Bytecode) -> Bytecode:
        """Optimize bytecode"""
        # Remove redundant operations
        optimized = Bytecode()
        optimized.constants = bytecode.constants
        optimized.functions = bytecode.functions
        optimized.events = bytecode.events
        optimized.imports = bytecode.imports
        optimized.source_hash = bytecode.source_hash
        optimized.version = bytecode.version
        
        skip_next = False
        for i, (op, arg) in enumerate(bytecode.ops):
            if skip_next:
                skip_next = False
                continue
            
            # Remove NOPs
            if op == BytecodeOp.NOP.value:
                continue
            
            # Optimize: PUSH then POP = NOP
            if (op == BytecodeOp.PUSH.value and 
                i + 1 < len(bytecode.ops) and 
                bytecode.ops[i + 1][0] == BytecodeOp.POP.value):
                skip_next = True
                continue
            
            optimized.add_op(op, arg)
        
        return optimized


# ─── Convenience Functions ───

def compile_script(source: str, filename: str = "<string>") -> Optional[Bytecode]:
    """Compile a script and return bytecode"""
    compiler = ScriptCompiler()
    bytecode = compiler.compile(source, filename)
    if compiler.has_errors():
        for err in compiler.get_errors():
            logging.error(err)
        return None
    return compiler.optimize(bytecode)


def compile_script_file(path: str) -> Optional[Bytecode]:
    """Compile a script file"""
    try:
        with open(path, 'r') as f:
            source = f.read()
        return compile_script(source, path)
    except Exception as e:
        logging.error(f"Failed to compile script {path}: {e}")
        return None


def disassemble(bytecode: Bytecode) -> str:
    """Disassemble bytecode to readable format"""
    lines = []
    lines.append(f"=== Bytecode v{bytecode.version} ===")
    lines.append(f"Source Hash: {bytecode.source_hash}")
    lines.append(f"Constants: {len(bytecode.constants)}")
    lines.append(f"Functions: {len(bytecode.functions)}")
    lines.append(f"Events: {len(bytecode.events)}")
    lines.append(f"Imports: {len(bytecode.imports)}")
    lines.append("")
    lines.append("Ops:")
    
    for i, (op, arg) in enumerate(bytecode.ops):
        op_name = BytecodeOp(op).name if isinstance(op, int) else str(op)
        if arg is not None:
            lines.append(f"  {i:4d}: {op_name} {arg}")
        else:
            lines.append(f"  {i:4d}: {op_name}")
    
    return "\n".join(lines)
