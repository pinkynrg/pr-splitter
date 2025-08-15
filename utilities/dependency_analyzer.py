from tree_sitter_languages import get_parser
from typing import List, Dict
import os


class DependencyAnalyzer:
    """
    Language-agnostic dependency analyzer using tree-sitter
    for accurate parsing across multiple languages
    """

    # Language mappings for tree-sitter
    LANGUAGE_MAPPINGS = {
        '.py': 'python',
        '.js': 'javascript',
        '.jsx': 'javascript',
        '.ts': 'typescript',
        '.tsx': 'typescript',
    }

    def __init__(self):
        self.parsers = {}
        self._initialize_parsers()

    def _initialize_parsers(self):
        """Initialize tree-sitter parsers for supported languages"""
        supported_languages = [
            'python',
            'javascript',
            'typescript',
        ]

        for lang in supported_languages:
            try:
                self.parsers[lang] = get_parser(lang)
            except Exception as e:
                print(f"Warning: Could not initialize parser for {lang}: {e}")

    @staticmethod
    def parse(parsed_files):
        """
        Main method to analyze dependencies 
        between changed files using tree-sitter
        """
        analyzer = DependencyAnalyzer()
        files_data = []

        for file in parsed_files:
            # Detect language from extension
            language = analyzer._detect_language(file['target_file'])

            # Extract content for tree-sitter parsing
            file_content = analyzer._reconstruct_file_content(file)

            # Parse dependencies based on language
            imports = []
            function_calls = []

            if file_content and language in analyzer.parsers:

                imports = analyzer._extract_dependencies(
                    file_content,
                    language
                )

                function_calls = analyzer._extract_function_calls(
                    file_content,
                    language
                )

            files_data.append({
                'path': file['target_file'],
                'is_new': file['is_new_file'],
                'is_modified': file['is_modified'],
                'is_deleted': file['is_deleted_file'],
                'language': language,
                'imports': imports,
                'function_calls': function_calls,
                'added_lines_count': len(file['added_lines']),
                'internal_dependencies': []
            })

        # Find internal dependencies
        for file_data in files_data:
            file_data['internal_dependencies'] = analyzer._find_internal_dependencies(
                file_data, files_data
            )

        return files_data

    def _reconstruct_file_content(self, file_info):
        """Reconstruct full file content from diff for tree-sitter parsing"""
        if file_info['is_new_file']:
            # For new files, added_lines IS the content
            return '\n'.join(file_info['added_lines'])
        else:
            # For modified files, we'd need the full file content
            # This is a limitation - we only have the diff
            # Return added lines for now, but note this isn't complete
            return '\n'.join(file_info['added_lines'])

    def _extract_dependencies(self, content: str, language: str) -> List[Dict]:
        """Extract dependencies using tree-sitter for the given language"""
        parser = self.parsers.get(language)
        if not parser:
            return []

        try:
            tree = parser.parse(bytes(content, 'utf8'))
            root_node = tree.root_node

            if language == 'python':
                return self._extract_python_imports(root_node)
            elif language in ['javascript', 'typescript']:
                return self._extract_js_imports(root_node)
            elif language == 'go':
                return self._extract_go_imports(root_node)
            elif language == 'rust':
                return self._extract_rust_imports(root_node)
            # Add more language handlers as needed

        except Exception as e:
            print(f"Tree-sitter parsing failed for {language}: {e}")
            return []

    def _extract_python_imports(self, root_node) -> List[Dict]:
        """Extract Python imports using tree-sitter"""
        imports = []

        def visit_node(node):
            if node.type == 'import_statement':
                # Handle: import module1, module2
                for child in node.children:
                    if child.type == 'dotted_name':
                        imports.append({
                            'module': child.text.decode('utf8'),
                            'type': 'import',
                            'line': node.start_point[0] + 1
                        })

            elif node.type == 'import_from_statement':
                # Handle: from module import name1, name2
                module = ''
                imported_name = ''
                for child in node.children:
                    if child.type == 'dotted_name':
                        # Check if this is the module name or the imported name
                        if not module:  # First dotted_name is the module
                            module = child.text.decode('utf8')
                        else:  # Second dotted_name is the imported name
                            imported_name = child.text.decode('utf8')
                
                if module and imported_name:
                    imports.append({
                        'module': module,
                        'name': imported_name,
                        'type': 'from_import',
                        'line': node.start_point[0] + 1
                    })

            for child in node.children:
                visit_node(child)

        visit_node(root_node)
        return imports

    def _extract_js_imports(self, root_node) -> List[Dict]:
        """Extract JavaScript/TypeScript imports using tree-sitter"""
        imports = []

        def visit_node(node):
            if node.type == 'import_statement':
                # Handle: import { name } from 'module'
                # Handle: import name from 'module'
                # Handle: import * as name from 'module'
                source = ''
                for child in node.children:
                    if child.type == 'string':
                        source = child.text.decode('utf8').strip("'\"")
                    elif child.type == 'import_clause':
                        # Handle named imports
                        for import_child in child.children:
                            if import_child.type == 'named_imports':
                                for specifier in import_child.children:
                                    if specifier.type == 'import_specifier':
                                        name = specifier.children[0].text.decode('utf8')
                                        imports.append({
                                            'module': source,
                                            'name': name,
                                            'type': 'named_import',
                                            'line': node.start_point[0] + 1
                                        })

                if source:
                    imports.append({
                        'module': source,
                        'type': 'import',
                        'line': node.start_point[0] + 1
                    })

            for child in node.children:
                visit_node(child)

        visit_node(root_node)
        return imports

    def _extract_function_calls(self, content: str, language: str) -> List[Dict]:
        """Extract function calls using tree-sitter"""
        parser = self.parsers.get(language)
        if not parser:
            return []

        try:
            tree = parser.parse(bytes(content, 'utf8'))
            root_node = tree.root_node
            function_calls = []

            def visit_node(node):
                if node.type == 'call_expression':
                    # Extract function name from call
                    func_name = self._extract_function_name(node)
                    if func_name:
                        function_calls.append({
                            'function': func_name,
                            'line': node.start_point[0] + 1,
                            'type': 'function_call'
                        })

                for child in node.children:
                    visit_node(child)

            visit_node(root_node)
            return function_calls

        except Exception as e:
            print(f"Function call extraction failed for {language}: {e}")
            return []

    def _extract_function_name(self, call_node):
        """Extract function name from a call expression node"""
        if not call_node.children:
            return None

        # The first child is usually the function being called
        func_node = call_node.children[0]

        if func_node.type == 'identifier':
            return func_node.text.decode('utf8')
        elif func_node.type == 'member_expression':
            # Handle cases like module.function()
            parts = []
            current = func_node
            while current:
                if current.type == 'identifier':
                    parts.insert(0, current.text.decode('utf8'))
                elif current.type == 'member_expression':
                    if current.children:
                        parts.insert(0, current.children[-1].text.decode('utf8'))
                current = current.children[0] if current.children else None
            return '.'.join(parts)

        return None

    def _find_internal_dependencies(self, file_data: Dict, all_files: List[Dict]) -> List[str]:
        """Find dependencies between changed files using enhanced import analysis"""
        internal_deps = set()

        for import_item in file_data['imports']:
            for other_file in all_files:
                if file_data['path'] != other_file['path']:
                    if self._import_refers_to_file(import_item, other_file):
                        internal_deps.add(other_file['path'])

        # Also check function calls for potential dependencies
        for call_item in file_data.get('function_calls', []):
            for other_file in all_files:
                if file_data['path'] != other_file['path']:
                    if self._call_refers_to_file(call_item, other_file):
                        internal_deps.add(other_file['path'])

        return list(internal_deps)

    def _import_refers_to_file(self, import_item: Dict, target_file: Dict) -> bool:
        """Check if an import refers to a target file"""
        target_path = target_file['path']
        module_name = import_item.get('module', '')

        # Get base filename without extension
        target_basename = os.path.splitext(os.path.basename(target_path))[0]

        if import_item['type'] in ['from_import', 'import']:
            # Python: from util import something -> util.py
            return module_name == target_basename

        elif import_item['type'] in ['named_import', 'import']:
            # JS/TS: from "./util" -> util.js/util.jsx/util.ts
            clean_module = module_name.lstrip('./')
            return (clean_module in target_path or 
                   any(target_path.endswith(f"{clean_module}.{ext}") 
                       for ext in ['js', 'jsx', 'ts', 'tsx']))

        elif import_item['type'] == 'use':
            # Rust: use crate::util -> util.rs
            return module_name.endswith(target_basename)

        elif import_item['type'] == 'import':
            # Go: import "util" -> util.go
            return module_name == target_basename

        return False

    def _call_refers_to_file(self, call_item: Dict, target_file: Dict) -> bool:
        """Check if a function call might refer to a target file"""
        # This is more heuristic - check if function name matches file name
        func_name = call_item['function']
        target_basename = os.path.splitext(os.path.basename(target_file['path']))[0]

        # Simple heuristic: if function name contains file name
        return target_basename.lower() in func_name.lower()

    def _detect_language(self, file_path: str) -> str:
        """Detect programming language from file extension"""
        ext = os.path.splitext(file_path)[1].lower()
        return self.LANGUAGE_MAPPINGS.get(ext, 'unknown')