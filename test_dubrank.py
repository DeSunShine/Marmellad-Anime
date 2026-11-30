import unittest,json,pathlib
from dubrank import rank
from build_marketplace import build
class Tests(unittest.TestCase):
    def row(self,studio,reviewer,score,title='1'):
        return dict(studio=studio,reviewer_id=reviewer,score=score,title_id=title,url='https://example.org/review')
    def test_empty(self): self.assertEqual(rank([],1),[])
    def test_dedupe(self):
        r=self.row('A','x',10); self.assertEqual(rank([r,r],1)[0]['review_count'],1)
    def test_title_specific(self):
        self.assertEqual(rank([self.row('A','x',9,'2')],1),[])
    def test_shrinkage(self):
        rows=[self.row('A','x',10)]+[self.row('B',str(i),9) for i in range(20)]
        self.assertEqual(rank(rows,1)[0]['studio'],'B')
    def test_invalid(self):
        with self.assertRaises(ValueError): rank([self.row('A','x',11)],1)
    def test_manifest(self):
        entries=json.loads(pathlib.Path('marketplace.json').read_text()); self.assertEqual(len(build(entries)),2)
if __name__=='__main__':unittest.main()
