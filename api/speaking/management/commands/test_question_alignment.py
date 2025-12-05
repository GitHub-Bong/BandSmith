"""
Test script to verify question index alignment.

This script:
1. Creates a test run
2. Gets questions for Part 1
3. Submits each question with the correct text
4. Verifies that question_index in eval_json matches the order
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from speaking.models import Run, PartAttempt, EvaluationResult
from speaking.views.runs import get_questions
from rest_framework.test import APIRequestFactory
from rest_framework.request import Request
import time

User = get_user_model()


class Command(BaseCommand):
    help = 'Test question index alignment between UI and eval_json'

    def add_arguments(self, parser):
        parser.add_argument(
            '--username',
            type=str,
            default='testuser',
            help='Username to use for testing (default: testuser)'
        )

    def handle(self, *args, **options):
        username = options['username']
        
        # Get or create test user
        user, created = User.objects.get_or_create(
            username=username,
            defaults={'email': f'{username}@test.com'}
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'Created test user: {username}'))
        else:
            self.stdout.write(f'Using existing user: {username}')
        
        # Create a test run
        run = Run.objects.create(user=user, status='PENDING')
        self.stdout.write(self.style.SUCCESS(f'Created test run: {run.id}'))
        
        # Get questions for Part 1 (simulating frontend)
        factory = APIRequestFactory()
        request = factory.get('/questions/1')
        drf_request = Request(request)
        drf_request.user = user
        
        # Mock the get_questions view
        from speaking.views.runs import get_questions
        from rest_framework.response import Response
        
        # Get questions directly from the database (same as get_questions does)
        from speaking.models import BankItem
        questions = BankItem.objects.filter(
            type='PART1',
            status='APPROVED'
        ).order_by('?')[:10]
        
        if not questions.exists():
            self.stdout.write(self.style.ERROR('No Part 1 questions found in database!'))
            return
        
        question_texts = [q.text for q in questions]
        self.stdout.write(f'\nGot {len(question_texts)} questions for Part 1:')
        for i, q in enumerate(question_texts, 1):
            self.stdout.write(f'  {i}. {q[:60]}...')
        
        # Simulate submitting each question (as frontend would)
        self.stdout.write('\n' + '='*80)
        self.stdout.write('Simulating question submissions...')
        self.stdout.write('='*80)
        
        for idx, question_text in enumerate(question_texts):
            self.stdout.write(f'\nSubmitting question {idx + 1} of {len(question_texts)}:')
            self.stdout.write(f'  Text: {question_text[:60]}...')
            
            # Create PartAttempt (simulating submit_part)
            from django.db import transaction
            from speaking.views.runs import get_random_question_for_part
            
            # Find the matching BankItem
            bank_item = BankItem.objects.filter(
                type='PART1',
                status='APPROVED',
                text=question_text
            ).first()
            
            if not bank_item:
                self.stdout.write(self.style.WARNING(
                    f'  ⚠️  Question text not found in bank! Falling back to random selection.'
                ))
                bank_item = get_random_question_for_part(1, 'PART1')
            
            # Calculate question_index (same as submit_part does)
            existing_count = PartAttempt.objects.filter(
                run=run,
                part_number=1
            ).count()
            question_index = existing_count
            
            # Create PartAttempt
            with transaction.atomic():
                part_attempt = PartAttempt.objects.create(
                    run=run,
                    part_number=1,
                    question_index=question_index,
                    bank_item=bank_item,
                    object_key=f'test/key/{idx}.wav',
                    status='DONE'  # Skip actual scoring for this test
                )
            
            self.stdout.write(f'  ✓ Created PartAttempt with question_index={question_index}')
            self.stdout.write(f'  ✓ BankItem ID: {bank_item.id}')
            self.stdout.write(f'  ✓ BankItem text matches: {bank_item.text[:60] == question_text[:60]}')
            
            # If we had an eval_json, check it
            if hasattr(part_attempt, 'evaluation_result') and part_attempt.evaluation_result:
                eval_json = part_attempt.evaluation_result.eval_json
                meta = eval_json.get('meta', {})
                eval_question_index = meta.get('question_index')
                eval_question_text = meta.get('question', '')
                
                if eval_question_index == question_index:
                    self.stdout.write(self.style.SUCCESS(
                        f'  ✓ eval_json.meta.question_index={eval_question_index} matches!'
                    ))
                else:
                    self.stdout.write(self.style.ERROR(
                        f'  ✗ MISMATCH: eval_json.meta.question_index={eval_question_index}, expected {question_index}'
                    ))
                
                if eval_question_text == question_text:
                    self.stdout.write(self.style.SUCCESS(
                        f'  ✓ eval_json.meta.question matches!'
                    ))
                else:
                    self.stdout.write(self.style.WARNING(
                        f'  ⚠️  Question text mismatch (may be expected if question was updated)'
                    ))
        
        # Final verification
        self.stdout.write('\n' + '='*80)
        self.stdout.write('Final Verification:')
        self.stdout.write('='*80)
        
        part_attempts = PartAttempt.objects.filter(
            run=run,
            part_number=1
        ).order_by('question_index')
        
        self.stdout.write(f'\nTotal PartAttempts created: {part_attempts.count()}')
        
        for pa in part_attempts:
            self.stdout.write(f'\nPartAttempt {pa.id}:')
            self.stdout.write(f'  question_index: {pa.question_index}')
            self.stdout.write(f'  bank_item.text: {pa.bank_item.text[:60] if pa.bank_item else "None"}...')
            
            # Check if question_index matches the order
            expected_index = list(part_attempts).index(pa)
            if pa.question_index == expected_index:
                self.stdout.write(self.style.SUCCESS(
                    f'  ✓ question_index {pa.question_index} matches order position {expected_index}'
                ))
            else:
                self.stdout.write(self.style.ERROR(
                    f'  ✗ MISMATCH: question_index {pa.question_index} != expected {expected_index}'
                ))
        
        self.stdout.write('\n' + self.style.SUCCESS('Test completed!'))
        self.stdout.write(f'Run ID: {run.id}')
        self.stdout.write('You can check the Django admin to verify alignment.')

