
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from .models import TaskList,TaskItem
class TaskflowTests(TestCase):
    def setUp(self):
        self.a=User.objects.create_user(username='alice',email='a@example.com',password='StrongPass123!')
        self.b=User.objects.create_user(username='bob',email='b@example.com',password='StrongPass123!')
        self.own=TaskList.objects.create(owner=self.a,name='My work')
        self.foreign=TaskList.objects.create(owner=self.b,name='Private')
    def test_auth_required(self):
        r=self.client.get(reverse('dashboard')); self.assertEqual(r.status_code,302)
    def test_foreign_list_is_hidden(self):
        self.client.login(username='alice',password='StrongPass123!')
        self.assertEqual(self.client.get(reverse('list_detail',args=[self.foreign.pk])).status_code,404)
    def test_cannot_write_to_foreign_list(self):
        self.client.login(username='alice',password='StrongPass123!')
        r=self.client.post(reverse('create_item',args=[self.foreign.pk]),{'text':'intrusion'})
        self.assertEqual(r.status_code,404); self.assertFalse(TaskItem.objects.filter(text='intrusion').exists())
    def test_create_toggle_untoggle(self):
        self.client.login(username='alice',password='StrongPass123!')
        self.client.post(reverse('create_item',args=[self.own.pk]),{'text':'Ship MVP'})
        item=self.own.items.get(text='Ship MVP')
        self.client.post(reverse('toggle_item',args=[self.own.pk,item.pk])); item.refresh_from_db(); self.assertTrue(item.is_done)
        self.client.post(reverse('toggle_item',args=[self.own.pk,item.pk])); item.refresh_from_db(); self.assertFalse(item.is_done)
    def test_duplicate_email_rejected(self):
        r=self.client.post(reverse('signup'),{'username':'alice2','email':'A@example.com','password1':'AnotherStrongPass123!','password2':'AnotherStrongPass123!'})
        self.assertEqual(r.status_code,200); self.assertContains(r,'An account with this email already exists.')


class AdvancedFeatureTests(TestCase):
    def setUp(self):
        from datetime import timedelta
        from django.utils import timezone
        self.today = timezone.localdate()
        self.td = timedelta
        self.a = User.objects.create_user(username='alice', email='a@example.com', password='StrongPass123!')
        self.b = User.objects.create_user(username='bob', email='b@example.com', password='StrongPass123!')
        self.client.login(username='alice', password='StrongPass123!')
        self.lst = TaskList.objects.create(owner=self.a, name='Work')

    def add(self, text, **kw):
        return TaskItem.objects.create(task_list=self.lst, text=text, **kw)

    def test_dashboard_renders_with_progress_and_attention(self):
        self.add('late one', due_date=self.today - self.td(days=2))
        self.add('finished', is_done=True)
        r = self.client.get(reverse('dashboard'))
        self.assertContains(r, 'OVERALL PROGRESS')
        self.assertContains(r, 'late one')
        self.assertEqual(r.context['percent'], 50)
        self.assertEqual(r.context['overdue'], 1)

    def test_ajax_toggle_returns_progress(self):
        item = self.add('a')
        self.add('b')
        r = self.client.post(reverse('toggle_item', args=[self.lst.pk, item.pk]), HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        data = r.json()
        self.assertTrue(data['is_done'])
        self.assertEqual(data['stats']['percent'], 50)
        item.refresh_from_db()
        self.assertIsNotNone(item.completed_at)

    def test_priority_due_date_and_overdue_flag(self):
        self.client.post(reverse('create_item', args=[self.lst.pk]),
                         {'text': 'Pay rent', 'priority': 'high', 'due_date': (self.today - self.td(days=1)).isoformat()})
        item = self.lst.items.get()
        self.assertEqual(item.priority, 'high')
        self.assertTrue(item.is_overdue)

    def test_search_sort_and_filter(self):
        self.add('Buy milk', priority='low')
        self.add('Call bank', priority='high')
        r = self.client.get(reverse('list_detail', args=[self.lst.pk]), {'q': 'milk'})
        self.assertEqual([i.text for i in r.context['items']], ['Buy milk'])
        r = self.client.get(reverse('list_detail', args=[self.lst.pk]), {'sort': 'priority'})
        self.assertEqual(r.context['items'][0].text, 'Call bank')
        self.assertFalse(r.context['sortable'])

    def test_bulk_add_and_clear_completed(self):
        self.client.post(reverse('bulk_create_items', args=[self.lst.pk]), {'lines': 'one\n\n two \nthree'})
        self.assertEqual(self.lst.items.count(), 3)
        self.lst.items.filter(text='one').update(is_done=True)
        self.client.post(reverse('clear_completed', args=[self.lst.pk]))
        self.assertEqual(self.lst.items.count(), 2)

    def test_reorder_persists_and_ignores_foreign_ids(self):
        x, y = self.add('x', position=0), self.add('y', position=1)
        other = TaskItem.objects.create(task_list=TaskList.objects.create(owner=self.b, name='B'), text='theirs', position=0)
        url = reverse('reorder_items', args=[self.lst.pk])
        r = self.client.post(url, data='{"order": [%d, %d, %d]}' % (y.pk, x.pk, other.pk), content_type='application/json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual([i.text for i in self.lst.items.all()], ['y', 'x'])
        other.refresh_from_db()
        self.assertEqual(other.position, 0)
        self.assertEqual(self.client.post(url, data='nope', content_type='application/json').status_code, 400)

    def test_duplicate_list_name_is_a_friendly_error(self):
        r = self.client.post(reverse('create_list'), {'name': 'work', 'emoji': '🚀'}, follow=True)
        self.assertContains(r, 'already have a list')
        self.assertEqual(TaskList.objects.filter(owner=self.a).count(), 1)

    def test_samples_are_added_once_and_scoped(self):
        self.client.post(reverse('add_samples'))
        n = TaskList.objects.filter(owner=self.a).count()
        self.assertGreater(n, 3)
        self.client.post(reverse('add_samples'))
        self.assertEqual(TaskList.objects.filter(owner=self.a).count(), n)
        self.assertEqual(TaskList.objects.filter(owner=self.b).count(), 0)

    def test_export_csv_and_foreign_access(self):
        self.add('csv task')
        self.assertContains(self.client.get(reverse('export_list', args=[self.lst.pk])), 'csv task')
        theirs = TaskList.objects.create(owner=self.b, name='Secret')
        for name in ('export_list',):
            self.assertEqual(self.client.get(reverse(name, args=[theirs.pk])).status_code, 404)
        for name in ('reorder_items', 'clear_completed', 'bulk_create_items', 'rename_list', 'delete_list'):
            self.assertEqual(self.client.post(reverse(name, args=[theirs.pk]), {}).status_code, 404)

    def test_detail_page_renders_all_controls(self):
        self.add('shown', due_date=self.today)
        r = self.client.get(reverse('list_detail', args=[self.lst.pk]))
        for needle in ('pc-fill', 'data-sortable', 'Add many', 'Today ·', 'theme-toggle'):
            self.assertContains(r, needle)
