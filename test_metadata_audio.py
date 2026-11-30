import unittest
from metadata import merge, matches, enrich
from audio_catalog import available_audio, choose_audio
class Tests(unittest.TestCase):
    def setUp(self):
        self.media={'id':9,'idMal':42,'title':{'native':'日本語','english':'English','romaji':'Nihongo'},'synonyms':['Alias']}
        self.shiki={'id':'42','malId':'42','russian':'Ёлка','synonyms':['Иное название']}
        self.video={'title_id':42,'episode':1,'video_id':'video-a','cut_id':'bd-cut'}
        self.track={**self.video,'kind':'embedded','language':'rus','studio':'A'}
    def test_titles(self):
        r=merge(self.media,self.shiki)
        self.assertEqual(r['titles']['ru'],'Ёлка')
        self.assertTrue(all(matches(r,q) for q in ['елка','日本語','english','Alias','Иное']))
    def test_wrong_id(self):
        with self.assertRaises(ValueError):merge(self.media,{**self.shiki,'malId':'43'})
    def test_missing_russian(self):
        self.assertIsNone(merge(self.media)['titles']['ru'])
    def test_enrich(self):
        self.assertEqual(enrich(self.media,lambda *_: {'animes':[self.shiki]})['display'],'Ёлка')
    def test_embedded(self):
        self.assertEqual(available_audio(self.video,[self.track]),[self.track])
    def test_external_guard(self):
        ext={**self.track,'kind':'external'}
        self.assertEqual(available_audio(self.video,[ext]),[])
        self.assertEqual(len(available_audio(self.video,[{**ext,'sync_verified':True}])),1)
        self.assertEqual(available_audio(self.video,[{**ext,'sync_verified':True,'cut_id':'tv-cut'}]),[])
    def test_wrong_episode(self):
        self.assertEqual(available_audio(self.video,[{**self.track,'episode':2}]),[])
    def test_ranking(self):
        b={**self.track,'studio':'B'}
        ratings=[{'title_id':42,'studio':'B','score':9,'review_count':20}]
        self.assertEqual(choose_audio(self.video,[self.track,b],ratings)[0]['studio'],'B')
        self.assertEqual(choose_audio(self.video,[self.track,b],ratings,'A')[0]['studio'],'A')
if __name__=='__main__':unittest.main()
