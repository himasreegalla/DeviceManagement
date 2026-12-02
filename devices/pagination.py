def paginate_devices(queryset, page, page_size):

    count = queryset.count()

    start = (page - 1) * page_size

    end = start + page_size

    if start >= count:
        results = []

    else:
        results = queryset[start:end]

    return {
        "count": count,
        "page": page,
        "page_size": page_size,
        "results": results
    }