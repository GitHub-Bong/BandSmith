"""
Django management command to import topics and questions from JSON files.

Usage:
    python manage.py import_questions
    docker compose exec api python manage.py import_questions
"""

import json
import os
from django.core.management.base import BaseCommand
from django.db import transaction
from speaking.models import Topic, BankItem


class Command(BaseCommand):
    help = 'Import topics and questions from JSON files (Part1QuestionList.json, Part2QuestionList.json, Part3QuestionList.json)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--part1-file',
            type=str,
            default='Part1QuestionList.json',
            help='Path to Part1QuestionList.json file (default: Part1QuestionList.json)'
        )
        parser.add_argument(
            '--part2-file',
            type=str,
            default='Part2QuestionList.json',
            help='Path to Part2QuestionList.json file (default: Part2QuestionList.json)'
        )
        parser.add_argument(
            '--part3-file',
            type=str,
            default='Part3QuestionList.json',
            help='Path to Part3QuestionList.json file (default: Part3QuestionList.json)'
        )
        parser.add_argument(
            '--status',
            type=str,
            choices=['DRAFT', 'APPROVED', 'ARCHIVED'],
            default='APPROVED',
            help='Status to assign to imported questions (default: APPROVED)'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Perform a dry run without actually importing data'
        )
        parser.add_argument(
            '--replace-part1-part3',
            action='store_true',
            help='Delete all existing Part 1 and Part 3 questions before importing new ones'
        )

    def handle(self, *args, **options):
        self.stdout.write("\n" + "=" * 70)
        self.stdout.write(self.style.SUCCESS("  IMPORT QUESTIONS FROM JSON FILES"))
        self.stdout.write("=" * 70)
        
        if options['dry_run']:
            self.stdout.write(self.style.WARNING("\n  DRY RUN MODE - No data will be saved\n"))
        
        # Get project root - go up from: api/speaking/management/commands/import_questions.py
        # This should get us to the project root where the JSON files are
        current_file = __file__
        # api/speaking/management/commands/import_questions.py -> go up 5 levels to project root
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(current_file)))))
        
        part1_file = options['part1_file']
        part2_file = options['part2_file']
        part3_file = options['part3_file']
        
        # Resolve file paths - try multiple locations
        if not os.path.isabs(part1_file):
            # Try project root first
            candidate = os.path.join(project_root, part1_file)
            if os.path.exists(candidate):
                part1_file = candidate
            else:
                # Try current directory (if run from project root)
                if os.path.exists(part1_file):
                    pass  # Use as-is
                else:
                    part1_file = candidate  # Use project root path anyway
        
        if not os.path.isabs(part2_file):
            candidate = os.path.join(project_root, part2_file)
            if os.path.exists(candidate):
                part2_file = candidate
            else:
                if os.path.exists(part2_file):
                    pass
                else:
                    part2_file = candidate
        
        if not os.path.isabs(part3_file):
            candidate = os.path.join(project_root, part3_file)
            if os.path.exists(candidate):
                part3_file = candidate
            else:
                if os.path.exists(part3_file):
                    pass
                else:
                    part3_file = candidate
        
        status = options['status']
        stats = {
            'topics_created': 0,
            'topics_existing': 0,
            'questions_created': 0,
            'questions_existing': 0,
            'questions_skipped': 0,
            'questions_deleted_part1': 0,
            'questions_deleted_part3': 0,
        }
        
        try:
            with transaction.atomic():
                # Delete existing Part 1 and Part 3 questions if requested
                if options['replace_part1_part3']:
                    if not options['dry_run']:
                        deleted_part1 = BankItem.objects.filter(type='PART1').delete()[0]
                        deleted_part3 = BankItem.objects.filter(type='PART3').delete()[0]
                        stats['questions_deleted_part1'] = deleted_part1
                        stats['questions_deleted_part3'] = deleted_part3
                        self.stdout.write(f"\n  Deleted {deleted_part1} Part 1 questions")
                        self.stdout.write(f"  Deleted {deleted_part3} Part 3 questions")
                    else:
                        count_part1 = BankItem.objects.filter(type='PART1').count()
                        count_part3 = BankItem.objects.filter(type='PART3').count()
                        stats['questions_deleted_part1'] = count_part1
                        stats['questions_deleted_part3'] = count_part3
                        self.stdout.write(f"\n  [DRY RUN] Would delete {count_part1} Part 1 questions")
                        self.stdout.write(f"  [DRY RUN] Would delete {count_part3} Part 3 questions")
                # Import Part 1 questions
                if os.path.exists(part1_file):
                    self.stdout.write(f"\n[1/3] Importing Part 1 questions from {os.path.basename(part1_file)}...")
                    self._import_part1(part1_file, status, stats, options['dry_run'])
                else:
                    self.stdout.write(self.style.WARNING(f"\n[1/3] Part 1 file not found: {part1_file}"))
                
                # Import Part 2 questions
                if os.path.exists(part2_file):
                    self.stdout.write(f"\n[2/3] Importing Part 2 questions from {os.path.basename(part2_file)}...")
                    self._import_part2(part2_file, status, stats, options['dry_run'])
                else:
                    self.stdout.write(self.style.WARNING(f"\n[2/3] Part 2 file not found: {part2_file}"))
                
                # Import Part 3 questions
                if os.path.exists(part3_file):
                    self.stdout.write(f"\n[3/3] Importing Part 3 questions from {os.path.basename(part3_file)}...")
                    self._import_part3(part3_file, status, stats, options['dry_run'])
                else:
                    self.stdout.write(self.style.WARNING(f"\n[3/3] Part 3 file not found: {part3_file}"))
                
                if options['dry_run']:
                    # Rollback transaction in dry run mode
                    transaction.set_rollback(True)
                    self.stdout.write(self.style.WARNING("\n  DRY RUN - Transaction rolled back"))
            
            # Print summary
            self.stdout.write("\n" + "=" * 70)
            self.stdout.write(self.style.SUCCESS("  IMPORT SUMMARY"))
            self.stdout.write("=" * 70)
            if options['replace_part1_part3']:
                self.stdout.write(f"  Questions deleted (Part 1): {stats['questions_deleted_part1']}")
                self.stdout.write(f"  Questions deleted (Part 3): {stats['questions_deleted_part3']}")
            self.stdout.write(f"  Topics created: {stats['topics_created']}")
            self.stdout.write(f"  Topics already existing: {stats['topics_existing']}")
            self.stdout.write(f"  Questions created: {stats['questions_created']}")
            self.stdout.write(f"  Questions already existing: {stats['questions_existing']}")
            self.stdout.write(f"  Questions skipped: {stats['questions_skipped']}")
            self.stdout.write("=" * 70)
            
            if options['dry_run']:
                self.stdout.write(self.style.WARNING("\n  This was a DRY RUN. Run without --dry-run to actually import."))
            else:
                self.stdout.write(self.style.SUCCESS("\n  ✓ Import completed successfully!"))
                
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"\n  ✗ Import failed: {e}"))
            import traceback
            self.stdout.write(traceback.format_exc())
            raise

    def _get_or_create_topic(self, topic_name, stats, dry_run=False):
        """Get or create a topic."""
        if dry_run:
            # Check if topic exists
            exists = Topic.objects.filter(name=topic_name).exists()
            if exists:
                stats['topics_existing'] += 1
            else:
                stats['topics_created'] += 1
            return None  # Return None in dry run
        else:
            topic, created = Topic.objects.get_or_create(name=topic_name)
            if created:
                stats['topics_created'] += 1
                self.stdout.write(f"    ✓ Created topic: {topic_name}")
            else:
                stats['topics_existing'] += 1
            return topic

    def _create_bank_item(self, topic, question_text, part_type, status, stats, dry_run=False):
        """Create a bank item if it doesn't exist."""
        if dry_run:
            exists = BankItem.objects.filter(text=question_text).exists()
            if exists:
                stats['questions_existing'] += 1
            else:
                stats['questions_created'] += 1
        else:
            bank_item, created = BankItem.objects.get_or_create(
                text=question_text,
                defaults={
                    'topic': topic,
                    'type': part_type,
                    'status': status
                }
            )
            if created:
                stats['questions_created'] += 1
            else:
                stats['questions_existing'] += 1
                # Update existing item if needed
                if bank_item.topic != topic or bank_item.type != part_type or bank_item.status != status:
                    bank_item.topic = topic
                    bank_item.type = part_type
                    bank_item.status = status
                    bank_item.save()
                    self.stdout.write(f"    ↻ Updated existing question: {question_text[:60]}...")

    def _import_part1(self, file_path, status, stats, dry_run=False):
        """Import Part 1 questions from JSON file."""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        question_count = 0
        for topic_name, questions in data.items():
            topic = self._get_or_create_topic(topic_name, stats, dry_run)
            
            if not dry_run and topic is None:
                topic = Topic.objects.get(name=topic_name)
            
            for question_text in questions:
                if not question_text.strip():
                    stats['questions_skipped'] += 1
                    continue
                
                self._create_bank_item(topic, question_text, 'PART1', status, stats, dry_run)
                question_count += 1
        
        self.stdout.write(f"    Processed {question_count} Part 1 questions")

    def _import_part2(self, file_path, status, stats, dry_run=False):
        """Import Part 2 questions from JSON file. Format as cue card with question and points."""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        question_count = 0
        for topic_name, question_data in data.items():
            topic = self._get_or_create_topic(topic_name, stats, dry_run)
            
            if not dry_run and topic is None:
                topic = Topic.objects.get(name=topic_name)
            
            # Part 2 has a single question per topic with points
            if isinstance(question_data, dict) and 'question' in question_data:
                question_text = question_data['question']
                points = question_data.get('points', [])
                
                if not question_text.strip():
                    stats['questions_skipped'] += 1
                    continue
                
                # Format as cue card: question on first line, then points with "-" prefix
                formatted_text = question_text.strip()
                if points:
                    formatted_text += "\n"
                    for point in points:
                        if point.strip():
                            formatted_text += f"- {point.strip()}\n"
                    formatted_text = formatted_text.rstrip()  # Remove trailing newline
                
                self._create_bank_item(topic, formatted_text, 'PART2', status, stats, dry_run)
                question_count += 1
            else:
                self.stdout.write(self.style.WARNING(f"    ⚠ Invalid format for topic '{topic_name}' in Part 2"))
                stats['questions_skipped'] += 1
        
        self.stdout.write(f"    Processed {question_count} Part 2 questions")

    def _import_part3(self, file_path, status, stats, dry_run=False):
        """Import Part 3 questions from JSON file."""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        question_count = 0
        for topic_name, questions in data.items():
            topic = self._get_or_create_topic(topic_name, stats, dry_run)
            
            if not dry_run and topic is None:
                topic = Topic.objects.get(name=topic_name)
            
            for question_text in questions:
                if not question_text.strip():
                    stats['questions_skipped'] += 1
                    continue
                
                self._create_bank_item(topic, question_text, 'PART3', status, stats, dry_run)
                question_count += 1
        
        self.stdout.write(f"    Processed {question_count} Part 3 questions")

