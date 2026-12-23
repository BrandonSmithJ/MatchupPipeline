from .BaseAPI import BaseAPI


class SD(BaseAPI): 
    """
    API interface to search and download EMIT scenes

    Search and download is implemented for:

    Current priority ordering:
        search:   
        download: 
    """
    search_sources   = ['planet']
    download_sources = ['planet']
