class LeafCandidateFinder:
    """Static class for identifying leaf candidate files that can be safely extracted first"""

    @staticmethod
    def parse(dependencies):
        """
        Get leaf candidates with explanations for why they're considered leaves

        Returns:
            List[Dict]: Each dict has 'path' and 'rationale' keys
        """
        candidates_with_rationale = []

        for file_dep in dependencies:
            if LeafCandidateFinder._is_leaf_candidate(file_dep, dependencies):
                rationale = LeafCandidateFinder._get_leaf_rationale(file_dep, dependencies)
                candidates_with_rationale.append({
                    'path': file_dep['path'],
                    'rationale': rationale
                })

        return candidates_with_rationale

    @staticmethod
    def _is_leaf_candidate(file_dep, all_dependencies):
        """
        Determine if a single file is a leaf candidate

        A file is a leaf candidate if:
        1. It has no internal dependencies (doesn't import from other changed files), OR
        2. It's a new file that only depends on stable/unchanged code, OR
        3. It's a self-contained feature (like a new component with its test)
        """

        # Rule 1: No internal dependencies at all
        if not file_dep['internal_dependencies']:
            return True

        # Rule 2: New file with minimal dependencies
        if file_dep['is_new'] and len(file_dep['internal_dependencies']) <= 1:
            # Allow one dependency if it's also a new leaf candidate
            if len(file_dep['internal_dependencies']) == 1:
                dep_path = file_dep['internal_dependencies'][0]
                dep_file = LeafCandidateFinder._find_dependency_info(dep_path, all_dependencies)
                if dep_file and dep_file['is_new'] and not dep_file['internal_dependencies']:
                    return True
            else:
                return True

        # Rule 3: Self-contained feature patterns
        if LeafCandidateFinder._is_self_contained_feature(file_dep, all_dependencies):
            return True

        return False

    @staticmethod
    def _find_dependency_info(file_path, all_dependencies):
        """Find dependency info for a specific file path"""
        for dep in all_dependencies:
            if dep['path'] == file_path:
                return dep
        return None

    @staticmethod
    def _is_self_contained_feature(file_dep, all_dependencies):
        """
        Check if this file is part of a self-contained feature

        Examples:
        - A React component that only imports its own test file
        - A utility that only imports its type definitions
        - A new API endpoint that only imports its own validation schema
        """
        file_path = file_dep['path']

        # Only consider files with very few dependencies
        if len(file_dep['internal_dependencies']) > 2:
            return False

        # Check if dependencies are related files (tests, types, etc.)
        for dep_path in file_dep['internal_dependencies']:
            if not LeafCandidateFinder._is_related_support_file(file_path, dep_path):
                return False

        # Check if any other files depend on this one
        dependents = LeafCandidateFinder._find_dependents(file_path, all_dependencies)

        # If other files depend on this, it might not be a leaf
        # Unless those dependents are also support files
        for dependent_path in dependents:
            if not LeafCandidateFinder._is_related_support_file(file_path, dependent_path):
                return False

        return True

    @staticmethod
    def _is_related_support_file(main_file, other_file):
        """
        Check if two files are related support files that should be grouped together

        Examples:
        - Component.jsx and Component.test.js
        - utils.py and utils_test.py
        - api.js and api.types.ts
        """
        main_basename = LeafCandidateFinder._get_file_basename(main_file)
        other_basename = LeafCandidateFinder._get_file_basename(other_file)

        # Test files
        if 'test' in other_basename.lower() or 'spec' in other_basename.lower():
            # Remove test/spec suffixes and compare
            clean_other = other_basename.lower().replace('test', '').replace('spec', '').replace('_', '').replace('.', '')
            clean_main = main_basename.lower().replace('_', '').replace('.', '')
            if clean_main in clean_other or clean_other in clean_main:
                return True

        # Type definition files
        if other_file.endswith('.d.ts') or 'types' in other_basename.lower():
            if main_basename.lower() in other_basename.lower():
                return True

        # Same base name with different extensions
        main_base = main_basename.split('.')[0]
        other_base = other_basename.split('.')[0]
        if main_base.lower() == other_base.lower():
            return True

        # Style files for components
        if main_file.endswith(('.jsx', '.tsx', '.vue')) and other_file.endswith(('.css', '.scss', '.less')):
            if main_base.lower() in other_basename.lower():
                return True

        return False

    @staticmethod
    def _get_file_basename(file_path):
        """Extract the basename from a file path"""
        return file_path.split('/')[-1]

    @staticmethod
    def _find_dependents(file_path, all_dependencies):
        """Find all files that depend on the given file"""
        dependents = []
        for dep in all_dependencies:
            if file_path in dep['internal_dependencies']:
                dependents.append(dep['path'])
        return dependents

    @staticmethod
    def _get_leaf_rationale(file_dep, all_dependencies):
        """Generate explanation for why this file is a leaf candidate"""
        if not file_dep['internal_dependencies']:
            if file_dep['is_new']:
                return "New file with no dependencies on other changed files"
            else:
                return "Modified file with no dependencies on other changed files"

        if file_dep['is_new'] and len(file_dep['internal_dependencies']) <= 1:
            return f"New file with minimal dependencies ({len(file_dep['internal_dependencies'])} internal dependency)"

        if LeafCandidateFinder._is_self_contained_feature(file_dep, all_dependencies):
            dep_count = len(file_dep['internal_dependencies'])
            return f"Self-contained feature with {dep_count} related support file{'s' if dep_count != 1 else ''}"

        return "Leaf candidate"
