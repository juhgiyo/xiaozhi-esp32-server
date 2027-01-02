import { getServiceUrl } from '../api';
import RequestService from '../httpRequest';

/**
 * Chores, events, and alarms. The promises fail with the message of the server, or with an empty message if the
 * server cannot be reached
 */
function request(method, path, data) {
    return new Promise((resolve, reject) => {
        const call = RequestService.sendRequest()
            .url(`${getServiceUrl()}/reminder${path}`)
            .method(method)
            .success((res) => resolve(res.data.data))
            .fail((res) => reject(new Error(res?.data?.msg || '')))
            .networkFail(() => reject(new Error('')));
        if (data) {
            call.data(data);
        }
        call.send();
    });
}

const query = (macAddress) => `?macAddress=${encodeURIComponent(macAddress)}`;

export default {
    list: (macAddress) => request('GET', query(macAddress)),
    // All reminders of one day with their status
    day: (macAddress, date) => request('GET', `/day/${date}${query(macAddress)}`),
    create: (reminder) => request('POST', '', reminder),
    update: (id, reminder) => request('PUT', `/${id}`, reminder),
    // The next dates of settings that are not saved yet
    preview: (reminder) => request('POST', '/preview', reminder),
    setEnabled: (id, enabled) => request('PUT', `/${id}/enabled/${enabled}`),
    // Status done or skipped, or pending to undo this
    setStatus: (id, date, status) => request('PUT', `/${id}/day/${date}/${status}`),
    remove: (id) => request('DELETE', `/${id}`),
    restore: (id) => request('POST', `/${id}/restore`),
};
