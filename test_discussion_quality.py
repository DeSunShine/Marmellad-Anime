import unittest
from discussion import lookup,mentions
from quality import select
class Tests(unittest.TestCase):
    def test_discussion_lookup(self):
        def req(path,params=None):
            if path=='animes/42':return {'id':42,'myanimelist_id':42,'topic_id':8,'fandubbers':['AniLiberty','A','AniLiberty']}
            return [{'id':1,'commentable_id':8,'commentable_type':'Topic','body':'AniLiberty хорошая','user_id':999}]
        r=lookup(42,req)
        self.assertEqual(r['known_studios'],['AniLiberty','A'])
        self.assertEqual(r['discussion_references'],[{'studio':'AniLiberty','url':'https://shikimori.io/comments/1','status':'unreviewed_mention'}])
    def test_no_fake_reviews(self):
        self.assertEqual(mentions(['AniLiberty'],[{'id':1,'commentable_id':8,'commentable_type':'Topic','body':'AniLiberty','is_offtopic':True}],8),[])
    def test_quality(self):
        a={'available':True,'verified':True,'height':1080,'original':True,'bitrate_mbps':24}
        b={**a,'height':720,'bitrate_mbps':5}
        c={**a,'verified':False,'height':2160}
        self.assertEqual(select([b,c,a]),[a,b])
        self.assertEqual(select([b,c,a],'smart',30),[b])
        self.assertEqual(select([b,c,a],'fast',10),[])
        self.assertEqual(select([b,c,a],'manual'),[b,a])
    def test_no_bandwidth_guess(self):
        with self.assertRaises(ValueError): select([],'smart')
if __name__=='__main__':unittest.main()
