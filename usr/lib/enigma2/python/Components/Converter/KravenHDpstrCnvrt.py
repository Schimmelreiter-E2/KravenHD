# -*- coding: utf-8 -*-

#  pstrCnvrt Converter
#
#  Coded/Modified/Adapted by oerlgrey
#  Based on openATV image source code
#
#  This code is licensed under the Creative Commons 
#  Attribution-NonCommercial-ShareAlike 3.0 Unported 
#  License. To view a copy of this license, visit
#  http://creativecommons.org/licenses/by-nc-sa/3.0/ 
#  or send a letter to Creative Commons, 559 Nathan 
#  Abbott Way, Stanford, California 94305, USA.
#
#  If you think this license infringes any rights,
#  please contact me at ochzoetna@gmail.com

# by digiteng...12-2019

from Components.Converter.Converter import Converter
from Components.Element import cached
from Components.config import config
import json, re, os
from threading import Thread

POSTER_LOADING = set()  # The posters that are being downloaded, for all the elements of the skin.

class KravenHDpstrCnvrt(Converter, object):
	def __init__(self, type):
		Converter.__init__(self, type)
		self.type = type
		self.posterpath = ""

	@cached
	def getText(self):
		if config.plugins.KravenHD.PosterPath.value:
			self.posterpath = os.path.join(config.plugins.KravenHD.PosterPath.value, "poster")
			if os.path.isdir(self.posterpath):
				event = self.source.event
				if event is None:
					return ""

				if not event is None:
					if self.type == "POSTER":
						self.evnt = event.getEventName()
						try:
							p = r'((.*?)) \([T](\d+)\)'
							e1 = re.search(p,self.evnt)
							if e1:
								jr = e1.group(1)
								self.evntNm = re.sub(r'\s+', '+', jr)
							else:
								self.evntNm = re.sub(r'\s+', '+', self.evnt)
							self.evntNmPstr = self.evntNm + ".jpg"
							if not os.path.exists(self.posterpath + "/%s.jpg" % (self.evntNm)):
								ses_ep = self.sessionEpisode(event)
								if ses_ep != "" and len(ses_ep) > 0:
									self.srch = "tv"
								else:
									self.srch = "multi"
								self.searchPoster()
							else:
								return self.evntNm
						except:
							pass
				else:
					return ""
			else:
				return ""
		else:
			return ""

	text = property(getText)

	def searchPoster(self):
		# The download runs in a thread. It would otherwise stop the user interface until the
		# server has answered, which takes minutes when there is no connection to the internet.
		poster = self.posterpath + "/%s.jpg" % (self.evntNm)
		if poster not in POSTER_LOADING:
			POSTER_LOADING.add(poster)
			Thread(target=self.loadPoster, args=(self.srch, self.evntNm, poster), name="KravenHDPoster", daemon=True).start()

	def loadPoster(self, srch, evntNm, poster):
		from twisted.internet import reactor
		from urllib.parse import quote
		from urllib.request import urlopen
		loaded = False
		try:
			url_json = "https://api.themoviedb.org/3/search/%s?api_key=3c3efcf47c3577558812bb9d64019d65&query=%s" % (srch, quote(evntNm, safe="+"))
			with urlopen(url_json, timeout=10) as res:
				imgP = json.load(res)['results'][0]['poster_path']
			with urlopen("https://image.tmdb.org/t/p/w185_and_h278_bestv2%s" % (imgP), timeout=10) as res:
				data = res.read()
			with open(poster + ".part", 'wb') as f:
				f.write(data)
			os.rename(poster + ".part", poster)
			loaded = True
		except Exception:
			pass
		reactor.callFromThread(self.posterLoaded, poster, loaded)

	def posterLoaded(self, poster, loaded):
		POSTER_LOADING.discard(poster)
		if loaded and self.source:  # Show the poster now and not only with the next change of the event.
			self.changed((self.CHANGED_ALL,))

	def sessionEpisode(self, event):
		fd = event.getShortDescription() + "\n" + event.getExtendedDescription()
		pattern = [r"(\d+). Staffel, Folge (\d+)", r"T(\d+) Ep.(\d+)", r"'Episodio (\d+)' T(\d+)"]
		for i in pattern:
			seg = re.search(i, fd)
			if seg:
				if re.search("Episodio",i):
					return "S" + seg.group(2).zfill(2) + "E" + seg.group(1).zfill(2)
				else :
					return "S" + seg.group(1).zfill(2) + "E" + seg.group(2).zfill(2)
		return ""
