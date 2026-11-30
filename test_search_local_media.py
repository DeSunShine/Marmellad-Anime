import unittest
from search_titles import search
from unittest.mock import patch
from local_media import player_args

class Tests(unittest.TestCase):
    def test_search(self):
        def req(path,params):
            self.assertEqual(path,'animes');self.assertEqual(params['search'],'Киберпанк');self.assertEqual(params['limit'],10)
            return [{'id':42310,'name':'Cyberpunk: Edgerunners','russian':'Киберпанк: Бегущие по краю','aired_on':'2022-09-13'}]
        self.assertEqual(search('Киберпанк',req)[0]['mal_id'],42310)
    def test_invalid(self):
        with self.assertRaises(ValueError):search('')
    @patch('local_media.sha256',side_effect=['v','a'])
    @patch('local_media.probe',side_effect=[{'path':'/v.mkv','video':[{}],'audio':[],'duration':10},{'path':'/a.mka','video':[],'audio':[{}],'duration':10}])
    def test_player(self,probe,sha):
        args=player_args('v','a',{'sync_verified':True,'video_sha256':'v','audio_sha256':'a'})
        self.assertIn('--audio-file=/a.mka',args)
        self.assertEqual(args[-1],'/v.mkv')
    @patch('local_media.probe',side_effect=[{'path':'/v.mkv','video':[{}],'audio':[],'duration':10},{'path':'/a.mka','video':[],'audio':[{}],'duration':10}])
    def test_unapproved(self,probe):
        with self.assertRaises(ValueError):player_args('v','a')
if __name__=='__main__':unittest.main()
