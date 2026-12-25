using UnityEngine;

public class PenguinSignPointing : MonoBehaviour
{
    [SerializeField] private PenguinExamination _penguinExaminator;
    [SerializeField] private Transform _playerCamera; 

    private Transform _currentPenguin;

    private void OnEnable()
    {
        _penguinExaminator.NeedFind += FindPenguin;
    }

    private void OnDisable()
    {
        _penguinExaminator.NeedFind -= FindPenguin;
    }

    private void Update()
    {
        if (_currentPenguin == null || _playerCamera == null) return;

        Vector3 dirToPenguin = _currentPenguin.position - _playerCamera.position;
        dirToPenguin.y = 0f;

        Vector3 playerForward = _playerCamera.forward;
        playerForward.y = 0f;

        float angle = Vector3.SignedAngle(playerForward, dirToPenguin, Vector3.up);

        transform.localEulerAngles = new Vector3(0f, 0f, -angle);
    }

    private void FindPenguin()
    {
        GameObject[] penguin = GameObject.FindGameObjectsWithTag("Penguin");
        
        int index = Random.Range(0, penguin.Length);

        _currentPenguin = penguin[index].transform;

        Debug.Log(penguin[index].name);
    }
}
