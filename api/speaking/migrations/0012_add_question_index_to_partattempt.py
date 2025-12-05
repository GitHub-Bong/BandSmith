# Generated manually to add question_index field back to PartAttempt

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('speaking', '0011_alter_partattempt_options_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='partattempt',
            name='question_index',
            field=models.IntegerField(default=0, help_text='Index of the question within the part (0-based). For Part 1 and 3 with multiple questions, this distinguishes between questions.'),
        ),
        migrations.AlterModelOptions(
            name='partattempt',
            options={'ordering': ['part_number', 'question_index']},
        ),
        migrations.AlterUniqueTogether(
            name='partattempt',
            unique_together={('run', 'part_number', 'question_index')},
        ),
    ]


